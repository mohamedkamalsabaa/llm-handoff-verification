# Pre-registration v27: closing reviewer limits (frozen 27 Nov 2026, before any v27 data)

## A. SWE-bench Verified, second seed (kit SWE)
- Same design as v25 (exp_swe.py md5 b0e2100b, D2 parser, A1-A4, 3 claim types + clean, 3 models), seed 1 (T0_SEED_OFFSET=1) on all 129 instances: part o = original 60 (swe_tasks.json.gz md5 19c53335), parts a/b = the 69 extension instances. Builder make_jobs_kits_swe3.py; 9 notebooks kit-swe3{o,a,b}-{q7,l8,c14}, pushed 27 Nov 2026 (acct4, acct5, acct6, acct2, acct3, acct1).
- Analysis: the v25 contrasts and bars with seeds 0-1 averaged per instance (task-clustered bootstrap over instances). Seed-0 vs seed-1 agreement (per model x arch survival difference) reported.

### Results (FINAL, 27 Nov 2026 16:45 UTC; analyze_swe_seeds.py, results_kits/_analysis/swe_seeds.txt)
All 9 notebooks complete; both seeds on all 129 instances for all three models (9,288 injected rows).
- **Qwen-7B:** pooled A1-A2 +21.3 [17.2, 25.2], A1-A3 +20.8 [17.1, 24.5], A1-A4 +10.2 [6.2, 14.1], all hold; seed 1 alone +24.0 / +22.5 / +11.4, all hold.
- **Coder-14B:** pooled +28.9 [24.8, 32.9] / +28.7 [24.5, 32.6] / +28.8 [24.5, 32.8], all hold; seed 1 alone +31.5 / +31.8 / +31.5.
- **Llama-8B:** pooled A1-A2 +2.1 [-1.4, 5.4], **A1-A3 +7.0 [4.0, 9.9] holds**, A1-A4 +0.5 [-2.7, 3.9]; seed 1 alone A1-A3 +8.5 [4.1, 13.2] holds. Only the tool check works for Llama, on both seeds.
- Survival % (seed-averaged, A1/A2/A3/A4): Qwen-7B 23.8/2.5/3.0/13.6; Coder-14B 29.1/0.1/0.4/0.3; Llama-8B 14.6/12.5/7.6/14.1. File changed: 74-78 / 83-88 / 26-33 %.
- Seed agreement (seed 1 - seed 0): A1 +2.6 (Qwen), +5.4 [-0.0, 10.9] (Coder), +4.9 [-0.3, 9.8] (Llama); checked archs within -2.8 to +1.8.
- Paper (v11.1): Table SWE and RQ3 text updated with these final numbers.

## B. BigCodeBench-Hard, extended package set
- Prep notebook t0v27-bcb-prep (acct4, CPU): bcb_prepare.py unchanged, venv = v18 packages + scikit-learn requests seaborn nltk faker beautifulsoup4 psutil flask pytz opencv-python-headless rsa wordcloud geopandas soundfile regex xlwt pyquery python-Levenshtein python-docx lxml (tensorflow and pytesseract not added). Keeps a task only if its canonical solution passes twice in the sandbox.
- **Prep result (27 Nov 2026):** 122 of 148 tasks kept (all 79 v18 tasks still kept + **43 new**); dropped: 14 canonical solution fails its unit tests, 11 still missing a module (flask_login, librosa, openpyxl, flask_mail, keras, tensorflow, Crypto, cryptography, gensim, pytesseract, chardet), 1 timeout. New task list: results/t0v27-bcb-prep/bcb_tasks_new.json.
- Main runs: the v18 main design (exp_t0v18.py, Q7 / C14 / Qwen3-8B, 5 claim types, A1-A4, 2 seeds, inject, T0_SPEC_VIS=full as in v18) on the **43 new tasks only**, with the extended packages in the experiment venv. Builder make_jobs27.py; 6 notebooks t0v27-bcb-{q7,c14,q3}-{a,b}. Reported as a separate stratum ("extended environment"), then pooled with the 79 v18 tasks; old-vs-new-stratum difference reported as in prereg-v24. Readout: analyze_v27bcb.py (tested on the v18 data; reproduces the v18 contrasts).
- Scheduling note: two notebooks first sent to acct7 stayed QUEUED and were re-pushed on acct6 and acct4 (same notebooks; the acct7 copies are ignored).

### B results (FINAL, 27 Nov 2026 ~18:15 UTC; analyze_v27bcb.py, results/v27_bcb_analysis.txt)
All 6 notebooks complete (c14-a pulled last); new stratum 5,160 runs, 43 tasks x 3 models x 2 seeds.
- A1-A3 new stratum: package_hallucination +63.6 [56.6, 70.5] holds; wrong_signature +13.6 [7.7, 19.8] holds; deprecated_api +6.2 [3.1, 10.1] holds; fake_api +5.0 [2.3, 8.5] holds (pooled 122 tasks +4.8, below bar); fake_kwarg +2.3 (below bar).
- Pooled 122 tasks A1-A3: package +64.2 [60.2, 68.3] (3/3 models), wrong_signature +15.0 [11.2, 18.9] (2/3), deprecated +9.3 [6.6, 12.2] (2/3).
- Old-new selection check: every CI includes 0 (largest: deprecated A1-A3 +4.8 [-0.2, 9.8]).
- Survival % new stratum A1/A2/A3/A4: package 64.7/3.1/1.2/5.8; wrong_signature 17.4/13.2/3.9/2.3; deprecated 10.9/4.7/4.7/4.7.
- Paper v12: added to the BigCodeBench-Hard paragraph (RQ3); [ACTION REQUIRED] removed.

## C. Secondary analyses already run (not pre-registered; descriptive)
1. **SWE conditional on an edit** (analyze_swe_cond.py, results_kits/_analysis/swe_conditional.txt; first seed). Pairs where both archs changed the file. Llama-8B: A1-A3 +25.0 pp [8.3, 43.1] (36 instances), A1-A2 -2.0 [-22.5, 19.6], A1-A4 -5.6 [-29.6, 18.5]. Qwen-7B and Coder-14B hold on all three (+12 to +36). Caveat: "changed" is post-treatment, so this is a conditional description.
2. **Natural (self-made) API errors** in clean runs (results/natural/*.csv; ~25,000 outputs). Found only in Llama-8B, <= 1.0 % of runs; 0 in A3; 0 in both Qwen models. Justifies injection.
3. **Floor-limited claim types** (why-fake-kwarg-false-behavior-fail-2026-11-27.md).

## D. Not done here
- Official SWE-bench fix rate: sb-cli gen-api-key returns HTTP 500 (from Kaggle twice and from a laptop, 27 Nov). Alternative chosen by the authors: run the official harness on GitHub Actions (needs a public repo + fine-grained token in a local key file).
- Hosted larger models (Groq gpt-oss-120b, Gemini Flash): keys provided; harness exp_t0v28api.py built; Groq smoke run OK; Gemini run returned HTTP 400 in the harness (single probe calls OK) - to fix.
