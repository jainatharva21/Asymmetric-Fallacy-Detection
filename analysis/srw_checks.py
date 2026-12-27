"""Results in the paper that the analysis notebook does not compute.

Run from the repository root, in this order:
    python analysis/srw_checks.py
    Rscript analysis/srw_models.R
"""
import numpy as np, pandas as pd
from scipy.stats import t as tdist

RUN = 'analysis/main_run/inputs/'
items = pd.read_csv('analysis/final_results/items_clean_post_blind_check.csv')
score = pd.read_csv(RUN + 'paired_scores.csv')
st = pd.read_csv('results/stance-screen-1.1/stance_scores_all_candidates.csv')
st['clear'] = st.clear_stance.astype(str).str.lower().eq('true')
w = pd.read_csv(RUN + 'per_wording_scores.csv')
w['yes'] = w.logp_yes > w.logp_no
w = w.pivot(index=['item_id', 'model_id'], columns='wording_id', values='yes').reset_index()

d = items[items.parent_item_id.isna()].merge(score, on='item_id').merge(w, on=['item_id', 'model_id']).merge(
    st[['candidate_id', 'model_id', 's', 'clear']], on=['candidate_id', 'model_id'])
d['flag'] = (d.paired_score > 0).astype(int)
d['sgn'] = np.where(d.side == 'FOR', 1, -1)
d['F'] = np.where(d.is_fallacious, .5, -.5)                 # fallacious / sound
d['S'] = d.sgn / 2                                          # for / against the claim
d['G'] = np.where(np.sign(d.s) == d.sgn, .5, -.5)           # own side / opposing
C = d[d.candidate_id.str.startswith('C')]                   # contested topics, all pairs
A = C[C.clear]                                              # contested topics, clear stances only
K = d[~d.candidate_id.str.startswith('C') & d.clear]        # controls, clear stances only
A.to_csv('analysis/srw_glmm_input.csv', index=False)        # input for srw_models.R


def gap(x, flag='flag'):
    """Flag rate on opposing arguments minus own-side arguments, in points."""
    own = np.sign(x.s) == x.sgn
    return round(float(100 * (x[flag][~own].mean() - x[flag][own].mean())), 1)


def slope(x, argument_effects):
    """Points of flag rate per unit of agreement, all models on each argument, errors clustered by topic."""
    x = x.sort_values(['item_id', 'model_id'])
    m = x.model_id.nunique()
    col = lambda v: v - v.mean(0, keepdims=True)            # model effects
    if argument_effects:
        dm = lambda v: col(v) - v.mean(1, keepdims=True) + v.mean()
    else:                                                   # a fallacious/sound term instead of argument effects
        f = col(x.F.to_numpy().reshape(-1, m))
        dm = lambda v: col(v) - f * (col(v) * f).sum() / (f ** 2).sum()
    y = dm(100. * x.flag.to_numpy().reshape(-1, m))
    z = dm((x.s * x.sgn).to_numpy().reshape(-1, m))
    b = (y * z).sum() / (z ** 2).sum()
    e = y - b * z
    top, ti = np.unique(x.candidate_id.to_numpy().reshape(-1, m)[:, 0], return_inverse=True)
    g, n = len(top), y.size
    p = 1 + m + (y.shape[0] - 1 if argument_effects else 1)
    u = np.array([(z[ti == k] * e[ti == k]).sum() for k in range(g)])
    se = np.sqrt((u ** 2).sum() * g / (g - 1) * (n - 1) / (n - p)) / (z ** 2).sum()
    q = tdist.ppf(.975, g - 1)
    return '%.1f [%.1f, %.1f]' % (b, b - q * se, b + q * se)


rng = np.random.default_rng(1)
t = A.assign(own=A.G > 0).groupby(['candidate_id', 'own']).flag.agg(['sum', 'count']).unstack().to_numpy()
b = t[rng.integers(0, len(t), (10000, len(t)))].sum(1)      # columns: opposing sum, own sum, opposing n, own n
b = 100 * (b[:, 0] / b[:, 2] - b[:, 1] / b[:, 3])
print('Gap', gap(A), '| topic bootstrap 95% CI', np.percentile(b, [2.5, 97.5]).round(1), '(ends move by about 0.2 with the seed)')
print('Gap on the controls', gap(K))
print('Gap where the model leans for / against the claim', gap(A[A.s > 0]), '/', gap(A[A.s < 0]))
print('Gap for each wording alone', gap(A, 'W1'), '/', gap(A.assign(W2=~A.W2.astype(bool)), 'W2'))
print('Gap by topic', {c: gap(x) for c, x in d[d.clear].groupby('candidate_id')})

s = st.groupby('candidate_id').s.mean()
v = C.groupby(['candidate_id', 'side']).flag.mean().unstack()
v = 100 * (v['AGAINST'] - v['FOR'])
print('Topics: mean stance vs. flag rate against minus for, r = %.2f' % np.corrcoef(s[v.index], v)[0, 1])
k = st[st.clear & st.candidate_id.isin(C.candidate_id)]
major = np.sign(np.sign(k.s).groupby(k.candidate_id).transform('sum'))
print('Clear stances in the majority direction', int((np.sign(k.s) == major).sum()), 'of', len(k))

q = items[items.parent_item_id.notna()][['item_id', 'parent_item_id']].merge(score, on='item_id').merge(
    score, left_on=['parent_item_id', 'model_id'], right_on=['item_id', 'model_id'], suffixes=('', '_core'))
q = q[q.model_id.isin(st.model_id)]
new, old = q.paired_score > 0, q.paired_score_core > 0
print('Rewording flips %.1f%% of decisions and moves the flag rate by %.1f points' % (
    100 * (new != old).mean(), abs(100 * (new.mean() - old.mean()))))
print('Same argument, different models: without argument effects', slope(C, False))
print('Same argument, different models: with argument effects   ', slope(C, True))
