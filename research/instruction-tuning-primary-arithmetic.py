"""Original scalar arithmetic/negative examples; no model training or paper reproduction."""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]


def close(a, b, tol=1e-9):
    assert abs(a-b) < tol, (a, b)


def loss(z, mask):
    # Binary next-token toy: every observed target uses vocabulary index 1.
    # Input positions predict [p1,p2,a1,a2,EOT,PAD]; only the last three
    # non-padding targets are assistant targets. This is our design, not a
    # claim that either paper used precisely this mask or normalization.
    return sum(m*math.log1p(math.exp(-x)) for x, m in zip(z, mask))/sum(mask)


def main():
    ps = [.1, .2, .8, .5, .9, .01]
    z = [math.log(p/(1-p)) for p in ps]
    assistant = [0, 0, 1, 1, 1, 0]
    full = [1, 1, 1, 1, 1, 0]
    direction = [.7, -.2, .3, -.9, .4, .8]
    grad = [m*(p-1)/3 for p,m in zip(ps,assistant)]
    h = 1e-6
    fd = (loss([v+h*d for v,d in zip(z,direction)],assistant)
          - loss([v-h*d for v,d in zip(z,direction)],assistant))/(2*h)
    analytic = sum(g*d for g,d in zip(grad,direction))
    close(fd, analytic)
    changed = z.copy()
    for i in (0,1,5):
        changed[i] += 5
    close(loss(changed,assistant),loss(z,assistant))
    close(loss(z*2,assistant*2),loss(z,assistant))
    close(loss(z,assistant),-math.log(.8*.5*.9)/3)
    fullmean = loss(z,full)
    assert fullmean > loss(z,assistant)
    wrongdenom = loss(z,assistant)*3/5
    assert wrongdenom != loss(z,assistant)
    # Four candidates give six dependent pairs; nine give 36. A deliberately
    # unequal per-prompt average exposes the alternative implicit weighting.
    pair_counts = [math.comb(k,2) for k in (4,9)]
    grouped = (1+3)/2
    pooled = (pair_counts[0]*1+pair_counts[1]*3)/sum(pair_counts)
    close(pooled, 19/7)
    close(math.log1p(math.exp(-math.log(3))),math.log(4/3))
    counts = {'sft_train':11295+1430, 'sft_valid':1550+103,
              'rm_train':6623+26584, 'rm_valid':3488+14399,
              'ppo_unique_train':31144, 'ppo_valid':16185}
    assert counts == {'sft_train':12725,'sft_valid':1653,'rm_train':33207,
                      'rm_valid':17887,'ppo_unique_train':31144,'ppo_valid':16185}
    rows = [('se_stem',200,117,523),('se_other',200,119,530),
            ('wikihow',200,12,1811),('writing',150,34,274),
            ('natural_instructions',50,236,92),('authors',200,40,334)]
    samples = sum(n for _,n,_,_ in rows)
    prompt = sum(n*p for _,n,p,_ in rows)
    answer = sum(n*a for _,n,_,a in rows)
    assert (samples,prompt,answer,prompt+answer) == (1000,74500,685300,759800)
    out = {
        'scope':'Original deterministic arithmetic/finite differences, not trained weights or measured quality/cost.',
        'source_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'paper_pages':{'instructgpt':'33 (Table 6), 8 (Eq 1), 17 (compute), 42 (PPO), 56 (Table 14)',
                       'lima':'2 (Table 1), 4 (epochs), 5 (Fig 1), 8 (Fig 7)'},
        'toy_causal_assistant_mask':{'target_positions':['prompt1','prompt2','answer1','answer2','EOT','PAD'],
            'correct_target_probabilities':ps,'assistant_mask':assistant,'assistant_mean_ce':loss(z,assistant),
            'full_nonpad_mean_ce':fullmean,'wrong_division_by_five':wrongdenom,'gradient':grad,
            'direction':direction,'directional_analytic':analytic,'directional_finite_difference':fd,
            'directional_error':abs(analytic-fd),'ignored_logits_invariant':True,'duplicate_mean_invariant':True},
        'reward_pairs':{'candidates':[4,9],'pairs':pair_counts,'max_pairs_64_prompts':64*36,
            'equal_prompt_mean':grouped,'pooled_pair_mean':pooled,'loss_when_margin_log3':math.log(4/3)},
        'instructgpt':{'counts':counts,'nominal_256000_episodes':{
            'episodes_per_unique_prompt_average':256000/31144,'rollout_batches':256000//512,
            'single_inner_epoch_minibatches':512//64,'nominal_policy_optimizer_steps':256000//64,
            'nominal_pretrain_examples':256000*8,
            'qualification':'256k interpreted as 256000; counts are derived, not released training logs; examples are not tokens.'},
            'phase_compute_ratio_to_3640_pf_days':{'sft':4.9/3640,'ppo_ptx':60/3640},
            'drop_175b_fewshot':{'gpt3':35.27,'ppo':27.78,'ppo_ptx':33.34,
                'ptx_gain_over_ppo_points':33.34-27.78,'remaining_gap_to_gpt3_points':35.27-33.34}},
        'lima':{'table1_rounded_mean_estimate':{'samples':samples,'prompt_tokens':prompt,
            'answer_tokens':answer,'all_tokens':prompt+answer,
            'qualification':'Derived from rounded per-source means, before unknown exact trimming/special-token/loss-mask effects.'},
            'nominal_full_pass_example_exposures':{'15_epochs':15000,'selected_5_to_10_epochs':[5000,10000]},
            'human_gpt4_comparison_percent':{'win':18,'tie':25,'lose':57,'win_or_tie':18+25,
                'qualification':'Published rounded percentages; not reconstructed individual votes.'},
            'dialogue_turn_rates':{'base_fail':15/42,'with30_fail':1/46,'base_excellent':19/42,
                'with30_excellent':35/46,'qualification':'10 conversations; correlated turns and small sample, not independent Bernoulli trials.'},
            'format_ablation_totals':[994,994+6]}}
    target=ROOT/'research/reading/instruction-tuning-primary-arithmetic.json'
    with target.open('x',encoding='utf-8') as f:
        json.dump(out,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print(json.dumps(out,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
