"""Replay bound complete dense scores, compute lexical/RRF candidates, and score actual CPU pairs."""
import argparse
import copy
from fractions import Fraction
import hashlib
import importlib.util
from importlib.metadata import version
import json
import math
from pathlib import Path
import shutil
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Rejected(Exception):
    def __init__(self, code, detail=""):
        self.code, self.detail = code, str(detail)
        super().__init__(code + (": " + self.detail if self.detail else ""))


def require(condition, code, detail=""):
    if not condition:
        raise Rejected(code, detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def pairs(rows):
    result = {}
    for key, value in rows:
        require(key not in result, "duplicate_json_key", key)
        result[key] = value
    return result


def finite_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), "nonfinite_json")
    elif isinstance(value, dict):
        for child in value.values():
            finite_tree(child)
    elif isinstance(value, list):
        for child in value:
            finite_tree(child)


def decode(text):
    def nonfinite(value):
        raise Rejected("nonfinite_json", value)
    try:
        result = json.loads(text, object_pairs_hook=pairs, parse_constant=nonfinite)
    except json.JSONDecodeError as error:
        raise Rejected("invalid_json", error) from error
    finite_tree(result)
    return result


def read(path):
    return decode(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def file_identity(path, relative_to=ROOT):
    path = Path(path)
    digest, count = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
            count += len(chunk)
    return {"path": path.relative_to(relative_to).as_posix(), "bytes": count, "sha256": digest.hexdigest()}


def verify_bindings(rows, root=ROOT):
    root = Path(root).resolve()
    for row in rows:
        path = (root / row["path"]).resolve()
        require(path.is_relative_to(root) and path.is_file(), "binding_mismatch", row["path"])
        digest, count = hashlib.sha256(), 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                count += len(chunk)
        require(count == row["bytes"] and digest.hexdigest() == row["sha256"], "binding_mismatch", row["path"])


def text_input(value, role):
    require(isinstance(value, str), "invalid_" + role)
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise Rejected("invalid_" + role, "unpaired surrogate") from error
    require(len(value) <= 4096, "text_too_long")
    require(bool(value.strip()), "empty_" + role)
    require(not any((ord(c) < 32 and c not in "\t\n\r") or ord(c) == 127 for c in value), "invalid_control")


def validate_scores(values, count):
    require(isinstance(values, list) and len(values) == count, "score_shape_mismatch")
    for value in values:
        require(type(value) in (int, float), "invalid_score")
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        require(finite, "nonfinite_score")
    return values


def fuse(routes, constant):
    require(type(constant) is int and 0 <= constant <= 10000, "invalid_constant")
    require(isinstance(routes, dict) and set(routes) == {"lexical", "dense"}, "invalid_route")
    contributions = {}
    for name, ids in routes.items():
        require(isinstance(ids, list) and all(isinstance(i, str) and i for i in ids), "invalid_route")
        require(len(ids) == len(set(ids)), "duplicate_candidate")
        for rank, doc_id in enumerate(ids, 1):
            contributions.setdefault(doc_id, []).append({"route": name, "rank": rank,
                                                        "fraction": str(Fraction(1, constant + rank))})
    ranked = []
    for doc_id, parts in contributions.items():
        total = sum((Fraction(p["fraction"]) for p in parts), Fraction())
        ranked.append({"doc_id": doc_id, "contributions": parts, "fraction": str(total), "score": float(total)})
    return sorted(ranked, key=lambda r: (-Fraction(r["fraction"]), r["doc_id"]))


class PairEncoder:
    def __init__(self, config):
        from transformers import AutoTokenizer
        self.config = copy.deepcopy(config)
        require(config["execution"] == {"device":"cpu","dtype":"float32","attention":"eager","threads":2,
                "batch_size":4,"eval":True,"inference_mode":True,"seed":0}, "execution_mismatch")
        for package, expected in config["runtime"].items():
            require(version(package) == expected, "runtime_mismatch", package)
        verify_bindings(config["model"]["file_bindings"])
        self.directory = (ROOT / config["model"]["directory"]).resolve()
        require(self.directory.is_relative_to(ROOT), "binding_mismatch")
        self.tokenizer = AutoTokenizer.from_pretrained(str(self.directory), local_files_only=True,
                                                       use_fast=True, trust_remote_code=False)
        require(type(self.tokenizer).__name__ == "XLMRobertaTokenizerFast", "tokenizer_mismatch")
        self.tokenizer.padding_side = self.tokenizer.truncation_side = "right"
        self.recipe_id = identity({k: config[k] for k in ["model","runtime","execution","pair_recipe"]})
        self.cache, self.model, self.loading_info = {}, None, None
        self.stats = {"forward_batches":0, "scored_pairs":0, "cache_hits":0,
                      "pair_tokenization_seconds":0.0, "forward_and_output_check_seconds":0.0}

    def query_check(self, query):
        text_input(query, "query")
        ids = self.tokenizer([query], add_special_tokens=False, verbose=False)["input_ids"][0]
        require(bool(ids), "empty_encoded_query")
        require(len(ids) <= self.config["pair_recipe"]["max_query_tokens"], "query_token_limit")
        return ids

    def prepare(self, query, document):
        self.query_check(query)
        text_input(document, "document")
        args = {"return_offsets_mapping":True, "return_attention_mask":True, "return_special_tokens_mask":True,
                "return_token_type_ids":True, "padding":False, "verbose":False}
        # Both calls are batch-pair calls even for a single pair. Never use truthiness of text_pair.
        before = self.tokenizer([query], text_pair=[document], truncation=False, **args)
        after = self.tokenizer([query], text_pair=[document], truncation="only_second",
                               max_length=self.config["pair_recipe"]["max_length"], **args)
        def describe(encoded):
            sequences = encoded.sequence_ids(0)
            strings = self.tokenizer.convert_ids_to_tokens(encoded["input_ids"][0])
            rows = []
            for i, (tid, token, sid, offset, special) in enumerate(zip(
                    encoded["input_ids"][0], strings, sequences, encoded["offset_mapping"][0],
                    encoded["special_tokens_mask"][0], strict=True)):
                original = query if sid == 0 else document if sid == 1 else None
                lo, hi = offset
                require(original is None or 0 <= lo <= hi <= len(original), "invalid_offset")
                rows.append({"position":i, "id":tid, "token":token, "sequence_id":sid, "native_offset":[lo,hi],
                             "raw_slice_at_native_offset":None if original is None else original[lo:hi],
                             "template_special":bool(special), "attention_mask":encoded["attention_mask"][0][i],
                             "token_type_id":encoded["token_type_ids"][0][i]})
            return rows
        full, kept = describe(before), describe(after)
        for sid in [0,1]:
            a = [(t["id"],t["native_offset"]) for t in full if t["sequence_id"] == sid]
            b = [(t["id"],t["native_offset"]) for t in kept if t["sequence_id"] == sid]
            require(bool(a) and bool(b), "empty_encoded_query" if sid == 0 else "empty_encoded_document")
            require(b == a if sid == 0 else b == a[:len(b)], "truncation_mismatch")
        encoded = {key:after[key][0] for key in ["input_ids","attention_mask","token_type_ids"]}
        require(all(x == 1 for x in encoded["attention_mask"]), "mask_mismatch")
        require(all(x == 0 for x in encoded["token_type_ids"]), "type_id_mismatch")
        return {"query":query, "document":document, "recipe_id":self.recipe_id,
                "full_length":len(full), "kept_length":len(kept), "truncated":len(full)!=len(kept),
                "full_tokens":full, "tokens":kept, "encoding":encoded,
                "query_tokens_removed":0, "document_tokens_removed":len(full)-len(kept),
                "normalizer_output":{"query":self.tokenizer.backend_tokenizer.normalizer.normalize_str(query),
                                     "document":self.tokenizer.backend_tokenizer.normalizer.normalize_str(document)},
                "offset_scope":"Native reported ranges, not proof of complete normalization alignment. Original text retained."}

    def load_model(self):
        if self.model is not None:
            return
        import torch
        from safetensors import safe_open
        from transformers import AutoModelForSequenceClassification
        torch.set_num_threads(2)
        torch.manual_seed(0)
        with safe_open(str(self.directory/"model.safetensors"), framework="pt", device="cpu") as handle:
            buffer = handle.get_tensor("roberta.embeddings.position_ids")
            require(buffer.shape == (1,514) and torch.equal(buffer, torch.arange(514).reshape(1,514)), "position_buffer_mismatch")
        model, info = AutoModelForSequenceClassification.from_pretrained(
            str(self.directory), local_files_only=True, trust_remote_code=False, use_safetensors=True,
            dtype=torch.float32, attn_implementation="eager", output_loading_info=True)
        require(not info.get("missing_keys") and not info.get("mismatched_keys") and not info.get("error_msgs"),
                "model_loading_mismatch", info)
        require(set(info.get("unexpected_keys",[])) <= {"roberta.embeddings.position_ids"}, "model_loading_mismatch", info)
        model = model.to("cpu").eval()
        require(model.config.num_labels == 1 and all(p.dtype == torch.float32 and p.device.type == "cpu"
                for p in model.parameters()), "model_dtype_mismatch")
        self.model, self.loading_info = model, info

    def pair_id(self, query, document):
        return identity({"recipe_id":self.recipe_id,"query":query,"document":document})

    def score_pairs(self, pairs_to_score, *, batch_size=None, use_cache=True):
        size = self.config["execution"]["batch_size"] if batch_size is None else batch_size
        require(type(size) is int and 1 <= size <= self.config["limits"]["max_batch"], "invalid_batch_size")
        pending, keys, hits = {}, [], 0
        started = time.perf_counter()
        # Prepare every new pair before model/cache/stats mutation.
        for query, document in pairs_to_score:
            key = self.pair_id(query, document)
            keys.append(key)
            if use_cache and key in self.cache:
                hits += 1
            elif key not in pending:
                pending[key] = self.prepare(query, document)
        token_seconds = time.perf_counter()-started
        work = sorted(pending.items(), key=lambda r:(-r[1]["kept_length"],r[0]))
        local, batches, forward_seconds = {}, 0, 0.0
        if work:
            self.load_model()
            import torch
            from transformers.models.xlm_roberta.modeling_xlm_roberta import create_position_ids_from_input_ids
            for start in range(0,len(work),size):
                subset = work[start:start+size]
                batch = self.tokenizer.pad([t["encoding"] for _,t in subset],padding=True,return_tensors="pt")
                positions = create_position_ids_from_input_ids(batch["input_ids"],1)
                stamp = time.perf_counter()
                with torch.inference_mode():
                    logits = self.model(**batch,return_dict=True).logits
                require(tuple(logits.shape) == (len(subset),1), "score_shape_mismatch")
                values = validate_scores(logits[:,0].tolist(),len(subset))
                forward_seconds += time.perf_counter()-stamp
                batches += 1
                for i,(key,trace) in enumerate(subset):
                    local[key] = {"pair_id":key,"trace":trace,"logit":values[i],
                                  "batch":{"size":len(subset),"padded_length":batch["input_ids"].shape[1],
                                           "input_ids":batch["input_ids"][i].tolist(),
                                           "attention_mask":batch["attention_mask"][i].tolist(),
                                           "native_position_ids":positions[i].tolist()}}
        if use_cache:
            self.cache.update(local)
        self.stats["cache_hits"] += hits
        self.stats["scored_pairs"] += len(local)
        self.stats["forward_batches"] += batches
        self.stats["pair_tokenization_seconds"] += token_seconds
        self.stats["forward_and_output_check_seconds"] += forward_seconds
        return [local[k] if k in local else self.cache[k] for k in keys]


def module_at(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LexicalAdapter:
    def __init__(self, corpus):
        self.original = corpus
        self.index_id, self.policy_id = corpus.index_id, corpus.policy_id
        self.profiles, self.snapshot = corpus.actors, corpus.snapshot

    def candidates(self, actor, query="", request=None):
        return [{**row, "payload_sha256":row["text_sha256"]} for row in self.original.candidates(actor,request)]


class Pipeline:
    FIELDS = {"request_id","source_key","actor_id","query","index_id","policy_id","dense_space_id","dense_view_id",
              "pipeline_id","lexical_k","dense_k","pool_k","return_k","rrf_c"}

    def __init__(self):
        self.config = read(HERE/"config.json")
        freeze = read(ROOT/"research/application-rerank-fixtures-freeze-v1.json")
        verify_bindings(freeze["files"])
        self.bindings = read(HERE/"upstream-bindings.json")["bindings"]
        lexical_path = "labs/88-lexical-retrieval/retrieval.py"
        self.source_paths = {row["path"]:row["path"] for row in self.bindings}
        # Lab90 replays the lexical scorer pinned before Lab88's JSONL reader changed.
        self.source_paths[lexical_path] = "labs/88-lexical-retrieval/results/reference-v1/inputs/retrieval.py"
        verify_bindings([{**row, "path": self.source_paths[row["path"]]} for row in self.bindings])
        self.bound = {r["path"]:r for r in self.bindings}
        self.dense = module_at("_lab89_for_rerank", ROOT/"labs/89-retrieval-vectors/retrieval.py")
        self.lexical = module_at("_lab88_for_rerank", ROOT/self.source_paths[lexical_path])
        self.sources = {r["key"]:r for r in read(HERE/"saved-sources.json")}
        self.pipeline_id = identity(self.config)
        require(self.pipeline_id == freeze["pipeline_id"],"binding_mismatch")
        self.corpora = {"toy":self.dense.ToyCorpus(read(HERE/"corpus.json"),read(HERE/"actors.json"))}
        upstream = read(ROOT/"labs/89-retrieval-vectors/lab87-inputs.json")
        for stage in ["S0","S1","S2","S3"]:
            self.corpora["lab87-"+stage] = self.dense.Lab87Corpus(upstream,stage)
        self.encoder = PairEncoder(self.config)
        self.saved_cache = {}

    def bound_json(self, name):
        require(name in self.bound, "binding_mismatch", name)
        if name not in self.saved_cache:
            verify_bindings([self.bound[name]])
            self.saved_cache[name] = read(ROOT/name)
        return self.saved_cache[name]

    def state_signature(self):
        return identity({"corpora":{k:{"snapshot":c.snapshot,"actors":c.actors,"index":c.index_id,"policy":c.policy_id}
                                     for k,c in self.corpora.items()},
                         "pair_cache":sorted(self.encoder.cache),"stats":self.encoder.stats})

    def live_view(self, corpus, actor, request):
        if isinstance(corpus,self.dense.Lab87Corpus) and corpus.stage == "S3":
            require(read(ROOT/"labs/87-traceable-index/results/reference-v1/active.json") ==
                    {"stage":"S3","index_id":corpus.index_id,"policy_id":corpus.policy_id},"stale_index")
        rows = sorted(corpus.candidates(actor,request),key=lambda r:r["doc_id"])
        descriptor = {"schema_version":"dense-view-v1","index_id":corpus.index_id,"policy_id":corpus.policy_id,
                      "profiles_id":self.dense.identity(corpus.actors),"actor_id":actor,"space_id":self.config["dense_space_id"],
                      "candidates":[{k:r[k] for k in ["doc_id","record_sha256","text_sha256"]} for r in rows]}
        return {"view_id":identity(descriptor),"descriptor":descriptor,"candidates":rows}

    def dense_result(self, source, view, request):
        saved = self.bound_json(source["response"]["path"])
        require(saved["request"]["query"] == request["query"] and saved["request"]["actor_id"] == request["actor_id"],
                "saved_query_mismatch")
        saved_view = self.bound_json(source["view"]["path"])["view"]
        require(saved_view == view and saved["view_id"] == view["view_id"], "saved_view_mismatch")
        require(saved["space_id"] == request["dense_space_id"] and saved["request"]["index_id"] == request["index_id"]
                and saved["request"]["policy_id"] == request["policy_id"],"saved_identity_mismatch")
        require(saved["status"] in {"ok","no_searchable_documents"}, "saved_route_unavailable",saved["status"])
        by_id = {r["doc_id"]:r for r in view["candidates"]}
        rows, excluded = saved["all_scores"], saved["excluded"]
        ids, excluded_ids = [r["doc_id"] for r in rows], [r["doc_id"] for r in excluded]
        require(len(ids) == len(set(ids)) and len(excluded_ids) == len(set(excluded_ids)), "duplicate_candidate")
        require(set(ids).isdisjoint(excluded_ids) and set(ids)|set(excluded_ids) == set(by_id), "saved_pool_mismatch")
        validate_scores([r["score"] for r in rows],len(rows))
        require(rows == sorted(rows,key=lambda r:(-r["score"],r["doc_id"])), "saved_order_mismatch")
        base = Path(source["response"]["path"]).parents[1]
        if rows:
            qentry = self.bound_json((base/"encodings"/(saved["query_encoding_id"]+".json")).as_posix())
            require(qentry["trace"]["raw_text"] == request["query"] and qentry["trace"]["role"] == "query"
                    and qentry["trace"]["space_id"] == request["dense_space_id"], "saved_identity_mismatch")
            for row in rows:
                current = by_id[row["doc_id"]]
                require(row["provenance"] == current["provenance"], "saved_identity_mismatch")
                entry = self.bound_json((base/"encodings"/(row["encoding_id"]+".json")).as_posix())
                require(entry["trace"]["raw_text"] == current["search_text"] and entry["trace"]["role"] == "document"
                        and entry["trace"]["space_id"] == request["dense_space_id"], "saved_identity_mismatch")
                self.dense.vector(entry["unit_vector"],512)
                self.dense.vector(qentry["unit_vector"],512)
                dot = math.fsum(a*b for a,b in zip(entry["unit_vector"],qentry["unit_vector"],strict=True))
                require(abs(dot-row["score"]) <= self.config["validation"]["saved_dot_atol"], "saved_score_mismatch")
        return copy.deepcopy(saved)

    def retrieve(self, request):
        try:
            return self._retrieve(request)
        except (self.dense.Rejected, self.lexical.RetrievalRejected) as error:
            raise Rejected(error.code,error.detail) from error

    def _retrieve(self, request):
        require(isinstance(request,dict) and set(request) == self.FIELDS,"invalid_request")
        for key in self.FIELDS-{"query","lexical_k","dense_k","pool_k","return_k","rrf_c"}:
            require(isinstance(request[key],str) and 0<len(request[key])<=128,"invalid_request",key)
        self.encoder.query_check(request["query"])
        # The inherited lexical input contract also bounds query codepoints.
        require(len(request["query"]) <= 1024,"query_codepoint_limit")
        for key in ["lexical_k","dense_k","pool_k","return_k"]:
            require(type(request[key]) is int and 1<=request[key]<=32,"invalid_budget",key)
        require(type(request["rrf_c"]) is int and 0<=request["rrf_c"]<=10000,"invalid_constant")
        require(request["pipeline_id"] == self.pipeline_id,"stale_pipeline")
        require(request["dense_space_id"] == self.config["dense_space_id"],"stale_space")
        require(request["source_key"] in self.sources,"unknown_source")
        source = self.sources[request["source_key"]]
        corpus = self.corpora["toy" if source["corpus"]=="toy" else "lab87-"+source["stage"]]
        require(request["actor_id"] in corpus.actors["actors"],"unknown_actor")
        require(request["index_id"] == corpus.index_id and request["policy_id"] == corpus.policy_id,"stale_index")
        view = self.live_view(corpus,request["actor_id"],request)
        require(request["dense_view_id"] == view["view_id"],"stale_view")
        dense = self.dense_result(source,view,request)
        lexical_engine = self.lexical.Retriever(LexicalAdapter(corpus),self.config["lexical"]["analyzer"],self.config["lexical"]["scoring"])
        lex_view = lexical_engine.view(request["actor_id"],request["query"],request)
        lex_request = {key:request[key] for key in ["actor_id","query","index_id","policy_id"]}
        lex_request.update(retrieval_id=lex_view["retrieval_id"],top_k=request["lexical_k"])
        lex = lexical_engine.search(lex_request)
        routes = {"lexical":[r["doc_id"] for r in lex["response"]["top"]],
                  "dense":[r["doc_id"] for r in dense["all_scores"][:request["dense_k"]]]}
        fusion = fuse(routes,request["rrf_c"])
        pool = fusion[:request["pool_k"]]
        by_id = {r["doc_id"]:r for r in view["candidates"]}
        require(all(r["doc_id"] in by_id for r in fusion),"forbidden_candidate")
        selected = [by_id[r["doc_id"]] for r in pool]
        encodings = self.encoder.score_pairs([(request["query"],r["search_text"]) for r in selected])
        ranked = [{"doc_id":r["doc_id"],"pair_id":e["pair_id"],"logit":e["logit"],
                   "record_sha256":r["record_sha256"],"text_sha256":r["text_sha256"],
                   "source":r["provenance"],"source_parts":corpus.locate(r,0,len(r["search_text"]))}
                  for r,e in zip(selected,encodings,strict=True)]
        ranked.sort(key=lambda r:(-r["logit"],r["doc_id"]))
        require(self.live_view(corpus,request["actor_id"],request) == view,"state_changed")
        return {"request":copy.deepcopy(request),"status":"ok" if ranked else "no_candidates",
                "history":{"stage":source["stage"],"historical":source["historical"]},
                "common_view":view,"lexical":lex,"dense_saved":dense,"dense_source":source["response"],
                "routes":routes,"fusion":fusion,"rerank_pool":pool,"not_sent_to_reranker":fusion[len(pool):],
                "reranked":ranked,"final":ranked[:request["return_k"]],
                "reranker_recipe_id":self.encoder.recipe_id,"current_view_rechecked":True,
                "timing_scope":"Dense scores/embeddings replayed from fixed Lab89 artifacts; not online encoder latency."}


def run_invalid(case, pipeline):
    before = pipeline.state_signature()
    kind, payload = case["kind"], case["payload"]
    try:
        if kind == "request":
            pipeline.retrieve(payload)
        elif kind == "pair":
            pipeline.encoder.prepare(payload["query"],payload["document"])
        elif kind == "scores":
            values = [{"@nan":math.nan,"@inf":math.inf}.get(v,v) if isinstance(v,str) else v for v in payload["values"]]
            validate_scores(values,payload["count"])
        elif kind == "fusion":
            fuse(payload["routes"],payload["constant"])
        elif kind == "json":
            decode(payload)
        elif kind == "binding":
            with tempfile.TemporaryDirectory(prefix="lab90-binding-") as folder:
                root = Path(folder)
                (root/payload["relative_path"]).write_bytes(payload["actual"].encode())
                raw = payload["expected"].encode()
                verify_bindings([{"path":payload["relative_path"],"bytes":len(raw),"sha256":sha(raw)}],root)
        else:
            raise ValueError(kind)
    except Rejected as error:
        after = pipeline.state_signature()
        require(before == after,"rejection_changed_state",case["id"])
        return {"id":case["id"],"kind":kind,"payload":payload,"code":error.code,"detail":error.detail,
                "before":before,"after":after}
    raise Rejected("invalid_fixture_accepted",case["id"])


def run(out):
    out = Path(out)
    require(not out.exists(),"output_exists")
    pipeline = Pipeline()
    out.mkdir(parents=True,exist_ok=False)
    files = sorted(p for p in HERE.iterdir() if p.is_file())
    for path in files:
        destination = out/"inputs/lab90"/path.name
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,destination)
    for row in pipeline.bindings:
        destination = out/"inputs/upstream"/row["path"]
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/pipeline.source_paths[row["path"]],destination)
    verify_bindings(pipeline.bindings, out/"inputs/upstream")
    requests = []
    for request in read(HERE/"requests.json"):
        before = pipeline.state_signature()
        try:
            result = pipeline.retrieve(request)
        except Rejected as error:
            require(pipeline.state_signature() == before,"rejection_changed_state",request["request_id"])
            result = {"request":request,"status":"rejected","code":error.code,"detail":error.detail,
                      "state_before":before,"state_after":pipeline.state_signature()}
        name = "requests/"+request["request_id"]+".json"
        write(out/name,result)
        requests.append({"path":name,"status":result["status"],"code":result.get("code")})
    diagnostics = read(HERE/"pair-cases.json")
    scored = pipeline.encoder.score_pairs([(r["query"],r["document"]) for r in diagnostics])
    write(out/"pair-diagnostics.json",[{"id":r["id"],"pair_id":e["pair_id"],"logit":e["logit"]}
                                     for r,e in zip(diagnostics,scored,strict=True)])
    invalid = [run_invalid(case,pipeline) for case in read(HERE/"invalid-inputs.json")]
    write(out/"invalid-results.json",invalid)
    for key,value in sorted(pipeline.encoder.cache.items()):
        write(out/"pairs"/(key+".json"),value)
    artifacts = []
    for path in sorted(out.rglob("*")):
        if path.is_file():
            row = file_identity(path, relative_to=out)
            artifacts.append(row)
    report = {"pipeline_id":pipeline.pipeline_id,"recipe_id":pipeline.encoder.recipe_id,
              "runtime":{key:version(key) for key in pipeline.config["runtime"]},
              "loading_info":pipeline.encoder.loading_info,"stats":pipeline.encoder.stats,
              "requests":requests,"invalid_count":len(invalid),"saved_pairs":len(pipeline.encoder.cache),
              "artifacts":artifacts,"training":False,"dense_model_rerun":False,
              "scope":"Fixed CPU reranker inference and bound replay/lexical/RRF only; no answer generation or quality claim."}
    write(out/"report.json",report)
    print(json.dumps({k:report[k] for k in ["requests","invalid_count","saved_pairs","stats","loading_info"]},ensure_ascii=False))


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace,self.dest,None) is not None:
            parser.error("Duplicate "+option_string)
        setattr(namespace,self.dest,values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--out",required=True,action=Once)
    args = parser.parse_args(argv)
    try:
        run(args.out)
    except Rejected as error:
        parser.exit(1,str(error)+"\n")


if __name__ == "__main__":
    main()
