# Kaggle GPU sharing (several chats render at the same time on ONE Kaggle account)
User (Dec 9 2026): 3 chats make 3 different videos at once. All share one account (sumersingh12), about 30 GPU h/week,
and Kaggle runs only a limited number of GPU sessions at once. Rules for every chat:
1. Use your OWN kernel slug (<reel>-render), never another reel's slug (a push replaces that kernel's run).
2. Before a long render: `kaggle kernels list --mine` and check what is running; log your run below (start, est. hours).
   If the push is refused because too many GPU sessions are running, wait and retry later - do not cancel another chat's kernel.
3. Test with 1-3 frames first; keep full renders efficient (EEVEE on T4 ~4-10 s/frame).
4. Never create extra Kaggle accounts (against Kaggle rules, risks a ban of all of them).

| reel | kernel slug | started (UTC) | est. GPU h | status |
|---|---|---|---|---|
| spotlight | spotlight-render-t (test 3 frames), then spotlight-render-a/b/... | 2026-12-09 15:35 | ~0.2 test, full ~4-6 | resumed Dec 10 00:45: CPU-only test spotlight-render-c (no GPU) |
| windlass | windlass-render-T (test 3 frames), later windlass-render-A | 2026-12-09 13:50 | ~0.2 test, full TBD | test QUEUED since 13:42 (account max 2 GPU sessions) |
| camel | camel-reel-render (blends in dataset camel-reel-blends) | 2026-12-12 13:15 | 0 | stuck QUEUED 3h+, rendered on CPU instead |
