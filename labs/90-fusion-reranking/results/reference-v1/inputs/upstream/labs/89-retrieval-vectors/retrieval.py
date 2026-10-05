"""Fixed CPU encoder + exact retrieval over source- and access-bound teaching inputs."""
import argparse
import copy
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


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def identity(value):
    return digest(canonical(value))


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate_json_key", key)
        result[key] = value
    return result


def reject_constant(value):
    raise Rejected("nonfinite_json", value)


def check_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), "nonfinite_json")
    elif isinstance(value, dict):
        for child in value.values():
            check_tree(child)
    elif isinstance(value, list):
        for child in value:
            check_tree(child)


def decode(text):
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=reject_constant)
    except json.JSONDecodeError as error:
        raise Rejected("invalid_json", error) from error
    check_tree(value)
    return value


def read(path):
    return decode(Path(path).read_text(encoding="utf-8"))


def write(path, value, *, escaped=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=escaped, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def check_text(text, code, maximum=4096, too_long=None):
    require(isinstance(text, str), code)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as error:
        raise Rejected(code, "unpaired surrogate") from error
    require(len(text) <= maximum, too_long or code)


def verify_bindings(rows, root=ROOT):
    root = Path(root).resolve()
    for row in rows:
        path = (root / row["path"]).resolve()
        require(path.is_relative_to(root) and path.is_file(), "binding_mismatch", row["path"])
        raw = path.read_bytes()
        require(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "binding_mismatch", row["path"])


def vector(values, dimension, minimum=1e-12):
    require(isinstance(values, list) and all(type(x) in (int, float) for x in values), "invalid_vector")
    require(len(values) == dimension, "dimension_mismatch")
    try:
        finite = all(math.isfinite(x) for x in values)
    except OverflowError:
        finite = False
    require(finite, "nonfinite_vector")
    norm = math.hypot(*values)
    require(math.isfinite(norm), "nonfinite_vector")
    require(norm > minimum, "zero_vector")
    return norm


def check_mask(mask, length):
    require(isinstance(mask, list) and len(mask) == length and
            all(type(x) is int and x in (0, 1) for x in mask), "invalid_mask")
    require(any(mask), "empty_mask")


def check_offset(text, offset):
    require(isinstance(offset, (list, tuple)) and len(offset) == 2
            and all(type(x) is int for x in offset)
            and 0 <= offset[0] <= offset[1] <= len(text), "invalid_offset")


def space_id(config, profile):
    return identity({"schema_version": "dense-space-v1", "model_id": config["model"]["id"],
                     "model_revision": config["model"]["revision"],
                     "model_files": [{k:v for k,v in row.items() if k != "path"} for row in config["model"]["file_bindings"]],
                     "runtime": config["runtime"], "execution": config["execution"], "profile": profile})


class Encoder:
    def __init__(self, config, profiles):
        from transformers import AutoTokenizer
        self.config, self.profiles = copy.deepcopy(config), copy.deepcopy(profiles)
        require(config["execution"] == {"device":"cpu", "dtype":"float32", "attention":"eager",
                "threads":2, "batch_size":4, "eval":True, "inference_mode":True, "seed":0}, "invalid_execution")
        require(config["model"]["dimension"] == 512, "invalid_dimension")
        for name, expected in config["runtime"].items():
            require(version(name) == expected, "runtime_mismatch", name)
        verify_bindings(config["model"]["file_bindings"])
        self.directory = (ROOT / config["model"]["directory"]).resolve()
        self.tokenizer = AutoTokenizer.from_pretrained(str(self.directory), local_files_only=True,
                                                       trust_remote_code=False, use_fast=True, do_lower_case=False)
        require(type(self.tokenizer).__name__ == "BertTokenizerFast", "tokenizer_mismatch")
        for profile in profiles.values():
            require(set(profile) == {"name","query_prefix","document_prefix","text_transform","do_lower_case",
                    "padding_side","truncation_side","max_length","pooling","normalization"}, "invalid_profile")
            require(profile["text_transform"] in {"none","python-lower"}
                    and profile["pooling"] in {"cls","masked-mean"} and profile["normalization"] == "l2"
                    and profile["do_lower_case"] is False and profile["padding_side"] == "right"
                    and profile["truncation_side"] == "right"
                    and type(profile["max_length"]) is int and 2 <= profile["max_length"] <= 512, "invalid_profile")
            for key in ["name","query_prefix","document_prefix"]:
                check_text(profile[key], "invalid_profile", 128)
        self.tokenizer.padding_side = self.tokenizer.truncation_side = "right"
        self.model = None
        self.loading_info = None
        self.cache = {}
        self.stats = {"forward_batches":0, "encoded_items":0, "cache_hits":0, "forward_seconds":0.0}

    def prepare(self, raw, role, profile):
        require(role in {"query","document"}, "invalid_role")
        check_text(raw, "invalid_query" if role == "query" else "invalid_document")
        transformed = raw.lower() if profile["text_transform"] == "python-lower" else raw
        prefix = profile["query_prefix"] if role == "query" else profile["document_prefix"]
        text = prefix + transformed
        trace = {"raw_text":raw, "transformed_text":transformed, "role":role, "encoder_input":text,
                 "prefix_codepoints":len(prefix), "space_id":space_id(self.config,profile)}
        if not raw.strip():
            return {**trace, "status":"empty_query" if role == "query" else "blank"}
        args = dict(add_special_tokens=True, padding=False, return_offsets_mapping=True,
                    return_attention_mask=True, return_special_tokens_mask=True,
                    return_token_type_ids=True, verbose=False)
        full = dict(self.tokenizer(text, truncation=False, **args))
        kept = dict(self.tokenizer(text, truncation=True, max_length=profile["max_length"], **args))
        full_content = [(i,list(o)) for i,o,m in zip(full["input_ids"],full["offset_mapping"],full["special_tokens_mask"]) if not m]
        content = [(i,list(o)) for i,o,m in zip(kept["input_ids"],kept["offset_mapping"],kept["special_tokens_mask"]) if not m]
        require(content == full_content[:len(content)], "truncation_mismatch")
        full_body = sum(end > len(prefix) for _,(_,end) in full_content)
        kept_body = sum(end > len(prefix) for _,(_,end) in content)
        status = "ok" if kept_body else "no_content_tokens" if not full_body else "query_truncated_empty" if role=="query" else "truncated_empty"
        rows = []
        for n,(token_id,offset,special,token) in enumerate(zip(kept["input_ids"],kept["offset_mapping"],
                kept["special_tokens_mask"],self.tokenizer.convert_ids_to_tokens(kept["input_ids"]))):
            check_offset(text, offset)
            start,end = offset
            rows.append({"position":n, "id":token_id, "token":token, "offset":list(offset), "slice":text[start:end],
                         "template_special":bool(special),
                         "source_literal_special":not special and token in self.tokenizer.all_special_tokens and text[start:end]==token})
        trace.update(status=status, full_token_count=len(full["input_ids"]), kept_token_count=len(kept["input_ids"]),
                     full_body_tokens=full_body, kept_body_tokens=kept_body, token_rows=rows,
                     encoding=kept, truncated=len(content)<len(full_content),
                     overflow=[{"id":i,"offset":o,"slice":text[o[0]:o[1]]} for i,o in full_content[len(content):]],
                     unknown_token_count=sum(i==self.tokenizer.unk_token_id for i,_ in content))
        return trace

    def load_model(self):
        if self.model is not None:
            return
        import torch
        from safetensors import safe_open
        from transformers import AutoModel
        torch.set_num_threads(self.config["execution"]["threads"])
        torch.manual_seed(self.config["execution"]["seed"])
        with safe_open(str(self.directory/"model.safetensors"), framework="pt", device="cpu") as handle:
            positions = handle.get_tensor("embeddings.position_ids")
            require(positions.shape == (1,512) and torch.equal(positions,torch.arange(512).reshape(1,512)),
                    "position_buffer_mismatch")
        model, info = AutoModel.from_pretrained(str(self.directory), local_files_only=True,
            trust_remote_code=False, use_safetensors=True, dtype=torch.float32,
            attn_implementation="eager", output_loading_info=True)
        require(not info.get("missing_keys") and not info.get("mismatched_keys") and not info.get("error_msgs"),
                "model_loading_mismatch", info)
        require(set(info.get("unexpected_keys",[])) <= {"embeddings.position_ids"}, "model_loading_mismatch",info)
        self.model = model.to("cpu").eval()
        require(all(p.dtype == torch.float32 and p.device.type=="cpu" for p in self.model.parameters()), "model_dtype_mismatch")
        self.loading_info = info

    def encoding_id(self, text, role, profile):
        return identity({"space_id":space_id(self.config,profile),"role":role,"raw_text":text})

    def encode_many(self, items, profile, *, batch_size=None, use_cache=True):
        keys, pending, seen = [], [], set()
        for text,role in items:
            key = self.encoding_id(text,role,profile)
            keys.append(key)
            if use_cache and key in self.cache:
                self.stats["cache_hits"] += 1
                continue
            if key not in seen:
                pending.append((key,self.prepare(text,role,profile)))
                seen.add(key)
        local = {}
        for key,trace in pending:
            if trace["status"] != "ok":
                local[key] = {"encoding_id":key, "trace":trace}
        work = sorted([(k,t) for k,t in pending if t["status"]=="ok"],
                      key=lambda row:(-row[1]["kept_token_count"],row[0]))
        batch_size = self.config["execution"]["batch_size"] if batch_size is None else batch_size
        require(type(batch_size) is int and 1 <= batch_size <= 16, "invalid_batch_size")
        if work:
            self.load_model()
            import torch
            for start in range(0,len(work),batch_size):
                rows = work[start:start+batch_size]
                sequences = [{key:t["encoding"][key] for key in ["input_ids","attention_mask","token_type_ids"]} for _,t in rows]
                batch = self.tokenizer.pad(sequences,padding=True,return_tensors="pt",verbose=False)
                for mask in batch["attention_mask"].tolist():
                    check_mask(mask,len(mask))
                stamp = time.perf_counter()
                with torch.inference_mode():
                    states = self.model(**batch).last_hidden_state
                    if profile["pooling"] == "cls":
                        raw = states[:,0,:]
                    else:
                        mask = batch["attention_mask"].unsqueeze(-1).to(states.dtype)
                        raw = (states*mask).sum(dim=1)/mask.sum(dim=1)
                    norms = torch.linalg.vector_norm(raw,dim=1)
                    require(bool(torch.isfinite(raw).all()) and bool(torch.isfinite(norms).all()),"nonfinite_vector")
                    require(bool((norms>self.config["validation"]["minimum_norm"]).all()),"zero_vector")
                    units = raw/norms.unsqueeze(1)
                elapsed = time.perf_counter()-stamp
                self.stats["forward_batches"] += 1
                self.stats["encoded_items"] += len(rows)
                self.stats["forward_seconds"] += elapsed
                for index,(key,trace) in enumerate(rows):
                    raw_list,unit_list = raw[index].tolist(),units[index].tolist()
                    vector(raw_list,512,self.config["validation"]["minimum_norm"])
                    require(abs(vector(unit_list,512)-1)<=self.config["validation"]["unit_norm_tolerance"],"unit_norm_mismatch")
                    local[key] = {"encoding_id":key,"trace":trace,"pooling":profile["pooling"],
                                  "raw_vector":raw_list,"raw_norm_float32":norms[index].item(),"unit_vector":unit_list,
                                  "batch": {"size":len(rows),"padded_length":batch["input_ids"].shape[1],
                                            "attention_mask":batch["attention_mask"][index].tolist()}}
        if use_cache:
            self.cache.update(local)
        return [local[k] if k in local else self.cache[k] for k in keys]


class ToyCorpus:
    def __init__(self, snapshot, actors):
        require(isinstance(snapshot,dict) and set(snapshot)=={"schema_version","collection_id","revision","documents"}
                and snapshot["schema_version"]=="dense-toy-corpus-v1", "invalid_snapshot")
        require(isinstance(snapshot["documents"],list) and len(snapshot["documents"])<=1024,"invalid_snapshot")
        for key in ["collection_id","revision"]:
            check_text(snapshot[key],"invalid_snapshot",128)
        all_groups = {g for a in actors["actors"].values() for g in a["groups"]}
        seen = set()
        for row in snapshot["documents"]:
            require(isinstance(row,dict) and set(row)=={"doc_id","revision","text","allow_groups"},"invalid_document")
            check_text(row["doc_id"],"invalid_document",128)
            check_text(row["revision"],"invalid_document",128)
            require(bool(row["doc_id"]) and row["doc_id"] not in seen,"duplicate_document")
            seen.add(row["doc_id"])
            check_text(row["text"],"invalid_document")
            groups = row["allow_groups"]
            require(isinstance(groups,list) and all(isinstance(g,str) for g in groups)
                    and len(groups)==len(set(groups)) and set(groups)<=all_groups,"invalid_access")
        self.snapshot,self.actors = copy.deepcopy(snapshot),copy.deepcopy(actors)
        self.index_id = identity(snapshot)
        self.policy_id = identity([{"doc_id":d["doc_id"],"allow_groups":d["allow_groups"]}
                                   for d in sorted(snapshot["documents"],key=lambda d:d["doc_id"])])

    def candidates(self, actor, request=None):
        if request is not None:
            require(request["index_id"]==self.index_id and request["policy_id"]==self.policy_id,"stale_index")
        require(actor in self.actors["actors"],"unknown_actor")
        groups = set(self.actors["actors"][actor]["groups"])
        return [{"doc_id":d["doc_id"],"search_text":d["text"],"record_sha256":identity(d),
                 "text_sha256":digest(d["text"].encode()),"provenance":copy.deepcopy(d),"source_kind":"toy_text"}
                for d in self.snapshot["documents"] if groups.intersection(d["allow_groups"])]

    def locate(self, row, start, end):
        text = row["search_text"]
        return [{"kind":"toy_text","doc_id":row["doc_id"],"codepoints":[start,end],
                 "utf8_text_bytes":[len(text[:start].encode()),len(text[:end].encode())],
                 "text":text[start:end]}]


class Lab87Corpus:
    def __init__(self, bindings, stage=None):
        verify_bindings(bindings["bindings"])
        self.stage = stage or bindings["default_stage"]
        require(self.stage in {"S0","S1","S2","S3"},"invalid_stage")
        base = ROOT/"labs/87-traceable-index"
        spec = importlib.util.spec_from_file_location("_lab87_for_dense",base/"index.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.module,self.versions = module,module.runtime_versions()
        self.actors = read(base/"profiles.json")
        self.snapshot = read(base/f"results/reference-v1/stages/{self.stage}/index.json")
        require(identity({k:v for k,v in self.snapshot.items() if k!="index_id"})==self.snapshot["index_id"],"binding_mismatch")
        if self.stage==bindings["default_stage"]:
            require(read(base/"results/reference-v1/active.json")=={
                "stage":self.stage,"index_id":self.snapshot["index_id"],"policy_id":self.snapshot["policy_id"]},"binding_mismatch")
        self.engine = module.Engine(read(base/"source-manifest.json"),self.actors)
        self.engine.active = copy.deepcopy(self.snapshot)
        self.index_id,self.policy_id = self.snapshot["index_id"],self.snapshot["policy_id"]
        self.source_entries = {identity(e["source"]):e for e in read(base/"source-manifest.json")["sources"]}
        self.normalized = {}

    def candidates(self, actor, request=None):
        supplied = {"actor_id":actor,"query":"" if request is None else request["query"],
                    "index_id":self.index_id if request is None else request["index_id"],
                    "policy_id":self.policy_id if request is None else request["policy_id"]}
        try:
            allowed = self.engine.candidates(supplied)
        except self.module.IndexRejected as error:
            raise Rejected(error.code,error.detail) from error
        return [{"doc_id":c["chunk_id"],"search_text":c["search_text"],"record_sha256":identity(c),
                 "text_sha256":digest(c["search_text"].encode()),"provenance":c,"source_kind":"lab87_chunk"} for c in allowed]

    def locate(self, row, start, end):
        chunk = row["provenance"]
        pieces = [("context:"+c["role"],c["span"]) for c in chunk["context"]]+[("body",chunk["body"])]
        require("\n".join(span["text"] for _,span in pieces)==row["search_text"],"source_assembly_mismatch")
        found,cursor = [],0
        for index,(role,span) in enumerate(pieces):
            length = len(span["text"])
            lo,hi = max(start,cursor),min(end,cursor+length)
            if lo<hi:
                key = identity(span["source"])
                if key not in self.normalized:
                    entry = self.source_entries[key]
                    raw = (ROOT/"labs/87-traceable-index/sources"/entry["path"]).read_bytes()
                    require(digest(raw)==entry["raw_sha256"],"binding_mismatch")
                    # Only normalize original bytes to validate coordinates; no parsing/chunking/index update.
                    self.normalized[key] = self.module.normalize(raw,len(raw))
                norm = self.normalized[key]
                cp0 = span["start_codepoint"]+lo-cursor
                cp1 = span["start_codepoint"]+hi-cursor
                text = row["search_text"][lo:hi]
                require(norm["text"][cp0:cp1]==text,"source_slice_mismatch")
                found.append({"kind":role,"source":span["source"],"raw_sha256":span["raw_sha256"],
                              "codepoints":[cp0,cp1],"raw_bytes":[norm["boundaries"][cp0],norm["boundaries"][cp1]],
                              "text":text})
            cursor += length
            if index<len(pieces)-1:
                if start<cursor+1 and end>cursor:
                    found.append({"kind":"synthetic_separator","text":"\n"})
                cursor += 1
        require("".join(p["text"] for p in found)==row["search_text"][start:end],"source_mapping_mismatch")
        return found


class Retriever:
    FIELDS = {"actor_id","query","index_id","policy_id","space_id","view_id","top_k"}

    def __init__(self, corpus, encoder, profile):
        self.corpus,self.encoder,self.profile = corpus,encoder,profile
        self.space_id = space_id(encoder.config,profile)

    def view(self, actor, request=None):
        rows = sorted(self.corpus.candidates(actor,request),key=lambda r:r["doc_id"])
        descriptor = {"schema_version":"dense-view-v1","index_id":self.corpus.index_id,"policy_id":self.corpus.policy_id,
                      "profiles_id":identity(self.corpus.actors),"actor_id":actor,"space_id":self.space_id,
                      "candidates":[{k:r[k] for k in ["doc_id","record_sha256","text_sha256"]} for r in rows]}
        return {"view_id":identity(descriptor),"descriptor":descriptor,"candidates":rows}

    def request(self, actor, query, top_k=4):
        view = self.view(actor)
        return {"actor_id":actor,"query":query,"top_k":top_k,"index_id":self.corpus.index_id,
                "policy_id":self.corpus.policy_id,"space_id":self.space_id,"view_id":view["view_id"]}

    def retrieve(self, request):
        require(isinstance(request,dict) and set(request)==self.FIELDS,"invalid_request")
        for key in self.FIELDS-{"query","top_k"}:
            check_text(request[key],"invalid_request",128)
        check_text(request["query"],"invalid_query",4096,"query_too_long")
        require(type(request["top_k"]) is int and 1<=request["top_k"]<=1024,"invalid_top_k")
        view = self.view(request["actor_id"],request)
        require(request["space_id"]==self.space_id,"stale_space")
        require(request["view_id"]==view["view_id"],"stale_view")
        valid,excluded = [],[]
        for row in view["candidates"]:
            trace = self.encoder.prepare(row["search_text"],"document",self.profile)
            if trace["status"]=="ok":
                valid.append(row)
            else:
                excluded.append({"doc_id":row["doc_id"],"reason":trace["status"],"trace":trace})
        response = {"request":copy.deepcopy(request),"view_id":view["view_id"],"space_id":self.space_id,
                    "allowed_count":len(view["candidates"]),"searchable_count":len(valid),"excluded":excluded,
                    "ranking":[],"all_scores":[],"candidate_metadata":view}
        if not valid:
            return {**response,"status":"no_searchable_documents"}
        query_trace = self.encoder.prepare(request["query"],"query",self.profile)
        if query_trace["status"]!="ok":
            return {**response,"status":query_trace["status"],"query_trace":query_trace}
        embeddings = self.encoder.encode_many([(r["search_text"],"document") for r in valid]+[(request["query"],"query")],self.profile)
        q = embeddings[-1]["unit_vector"]
        response["query_encoding_id"] = embeddings[-1]["encoding_id"]
        mappings = []
        for row,emb in zip(valid,embeddings[:-1]):
            score = math.fsum(x*y for x,y in zip(q,emb["unit_vector"]))
            response["all_scores"].append({"doc_id":row["doc_id"],"encoding_id":emb["encoding_id"],"score":score,
                                          "provenance":row["provenance"]})
            trace = emb["trace"]
            mapping = {"doc_id":row["doc_id"],"encoding_id":emb["encoding_id"],"token_sources":[]}
            if trace["raw_text"]!=trace["transformed_text"]:
                mapping["status"]="transformed_text_no_direct_source_offsets"
            else:
                mapping["status"]="mapped"
                for token in trace["token_rows"]:
                    if token["template_special"]:
                        continue
                    lo,hi = token["offset"]
                    prefix = trace["prefix_codepoints"]
                    parts = self.corpus.locate(row,max(lo-prefix,0),max(hi-prefix,0)) if hi>prefix else []
                    mapping["token_sources"].append({"position":token["position"],"parts":parts})
            mappings.append(mapping)
        response["token_source_mappings"] = mappings
        response["all_scores"].sort(key=lambda r:(-r["score"],r["doc_id"]))
        response["ranking"] = response["all_scores"][:request["top_k"]]
        import numpy as np
        matrix = np.asarray([e["unit_vector"] for e in embeddings[:-1]],dtype=np.float64)
        other = matrix@np.asarray(q,dtype=np.float64)
        by_id = {r["doc_id"]:r["score"] for r in response["all_scores"]}
        differences = [abs(float(score)-by_id[row["doc_id"]]) for score,row in zip(other,valid)]
        require(max(differences,default=0)<=self.encoder.config["validation"]["dot_crosscheck_atol"],"dot_crosscheck_failed")
        response["matrix_crosscheck"] = {"dtype":"float64","max_absolute_difference":max(differences,default=0),
                                       "scores":[{"doc_id":r["doc_id"],"score":float(s)} for r,s in zip(valid,other)]}
        return {**response,"status":"ok"}


def verify_inputs():
    freeze = read(ROOT/"research/application-dense-fixtures-freeze-v1.json")
    verify_bindings(freeze["files"])
    verify_bindings(read(HERE/"lab87-inputs.json")["bindings"])
    return freeze


def run_invalid(case, retriever):
    kind,payload = case["kind"],case["payload"]
    before = identity({"snapshot":retriever.corpus.snapshot,"cache":sorted(retriever.encoder.cache),
                       "stats":retriever.encoder.stats})
    try:
        if kind=="request":
            retriever.retrieve(payload)
        elif kind=="corpus":
            ToyCorpus(payload,retriever.corpus.actors)
        elif kind=="vector":
            translated = [{"@nan":math.nan,"@inf":math.inf}.get(x,x) if isinstance(x,str) else x for x in payload["vector"]]
            vector(translated,payload["dimension"])
        elif kind=="mask":
            check_mask(payload["mask"],payload["length"])
        elif kind=="offset":
            check_offset(payload["text"],payload["offset"])
        elif kind=="json":
            decode(payload)
        elif kind=="binding":
            with tempfile.TemporaryDirectory(prefix="lab89-binding-") as name:
                root = Path(name)
                (root/payload["relative_path"]).write_bytes(payload["actual_text"].encode())
                expected = payload["expected_text"].encode()
                verify_bindings([{"path":payload["relative_path"],"bytes":len(expected),"sha256":digest(expected)}],root)
        else:
            raise ValueError("Unknown fixture kind")
    except Rejected as error:
        after = identity({"snapshot":retriever.corpus.snapshot,"cache":sorted(retriever.encoder.cache),
                          "stats":retriever.encoder.stats})
        require(before==after,"failure_changed_state",case["id"])
        require(error.code==case["expected_error"],"unexpected_rejection",case["id"]+": "+error.code)
        return {"id":case["id"],"kind":kind,"payload":payload,"actual_error":error.code,
                "before_state":before,"after_state":after}
    raise Rejected("expected_rejection_missing",case["id"])


def record_response(out, relative, response):
    record = copy.deepcopy(response)
    view = record.pop("candidate_metadata")
    mappings = record.pop("token_source_mappings",None)
    target = out/"views"/(view["view_id"]+".json")
    if not target.exists():
        write(target,{"view":view,"token_source_mappings":mappings,
                      "mapping_scope":"No model/vector/mapping claim for a view first seen with an empty response." if mappings is None else "Actual kept-token source mappings."})
    record["view_path"] = target.relative_to(out).as_posix()
    write(out/relative,record)
    return {"path":relative,"status":record["status"],"view_id":record["view_id"],
            "allowed_count":record["allowed_count"],"searchable_count":record["searchable_count"],
            "ranking":[{"doc_id":r["doc_id"],"score":r["score"]} for r in record["ranking"]]}


def run(out):
    out = Path(out).resolve()
    require(not out.exists(),"output_exists",out)
    freeze = verify_inputs()
    config,profiles = read(HERE/"config.json"),read(HERE/"encoder-profiles.json")
    encoder = Encoder(config,profiles)
    toy = ToyCorpus(read(HERE/"corpus.json"),read(HERE/"actors.json"))
    retriever = Retriever(toy,encoder,profiles["main"])
    upstream = read(HERE/"lab87-inputs.json")
    out.mkdir(parents=True)
    try:
        for entry in freeze["files"]:
            destination = out/"inputs"/Path(entry["path"]).name
            destination.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT/entry["path"],destination)
        for name in ["retrieval.py","test_retrieval.py","README.md"]:
            require((HERE/name).is_file(),"source_missing",name)
            shutil.copyfile(HERE/name,out/"inputs"/name)
        write(out/"upstream-bindings.json",upstream["bindings"])
        invalid = [run_invalid(case,retriever) for case in read(HERE/"invalid-inputs.json")]
        write(out/"invalid-results.json",invalid,escaped=True)
        boundary = read(HERE/"tokenizer-cases.json")
        texts = list(boundary["texts"])
        texts.extend({"id":r["id"],"role":r["role"],"text":r["repeat"]*r["count"]+r["suffix"]} for r in boundary["generated_texts"])
        traces = [{"id":r["id"],"trace":encoder.prepare(r["text"],r["role"],profiles["main"])} for r in texts]
        write(out/"tokenizer-results.json",traces)
        summaries = []
        for case in read(HERE/"requests.json"):
            active = Retriever(toy,encoder,profiles[case["profile"]])
            response = active.retrieve(case["request"])
            summaries.append(record_response(out,"toy/"+case["id"]+".json",response))
        restored = {}
        for case in upstream["cases"]:
            stage = case["stage"]
            if stage not in restored:
                restored[stage] = Lab87Corpus(upstream,stage)
            corpus = restored[stage]
            active = Retriever(corpus,encoder,profiles["main"])
            old_request = case["request"]
            request = active.request(old_request["actor_id"],old_request["query"],old_request["top_k"])
            request.update(index_id=old_request["index_id"],policy_id=old_request["policy_id"])
            response = active.retrieve(request)
            response.update(stage=stage,historical=stage!=upstream["default_stage"],
                            adapted_from="Frozen Lab88 request; lexical analyzer/scoring/retrieval_id fields are not used.")
            reference = read(ROOT/f"labs/87-traceable-index/results/reference-v1/stages/{stage}/candidate-pools.json")
            expected_ids = sorted(reference[request["actor_id"]]["chunk_ids"])
            require(sorted(r["doc_id"] for r in response["candidate_metadata"]["candidates"])==expected_ids,"upstream_access_mismatch")
            summaries.append(record_response(out,"lab87/"+case["case_id"]+".json",response))
        for key,record in encoder.cache.items():
            write(out/"encodings"/(key+".json"),record)
        verify_bindings(upstream["bindings"])  # No index/source/policy bytes were changed by the experiment.
        artifacts = []
        for path in sorted(out.rglob("*")):
            if path.is_file():
                raw = path.read_bytes()
                artifacts.append({"path":path.relative_to(out).as_posix(),"bytes":len(raw),"sha256":digest(raw)})
        report = {"status":"completed","scope":"Fixed CPU forward and exact scanning, not training/ANN/quality guarantee",
                  "input_freeze_commit":"e0bb6e6","runtime":config["runtime"],"execution":config["execution"],
                  "model":config["model"],"loading_info":encoder.loading_info,"stats":encoder.stats,
                  "cache_entries":len(encoder.cache),"request_summaries":summaries,"invalid_count":len(invalid),
                  "tokenizer_cases":len(traces),"artifacts":artifacts,"independent_review":False}
        write(out/"report.json",report)
        return report
    except Exception as error:
        write(out/"failure.json",{"status":"failed","type":type(error).__name__,"code":getattr(error,"code",None),"detail":str(error)})
        raise


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace,self.dest,None) is not None:
            parser.error("duplicate option: "+str(option_string))
        setattr(namespace,self.dest,values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--out",required=True,action=Once)
    args = parser.parse_args(argv)
    try:
        report = run(args.out)
    except Rejected as error:
        parser.exit(1,str(error)+"\n")
    print(json.dumps({"status":report["status"],"requests":len(report["request_summaries"]),
                      "encoding_entries":report["cache_entries"],"invalid_count":report["invalid_count"],
                      "stats":report["stats"],"training":False},ensure_ascii=False))


if __name__ == "__main__":
    main()
