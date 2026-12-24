# KidSafe daily videos

`videos.json` is the list the personal KidSafe Video build collects. Newest first; keep at most 100.
Each entry needs `id` (11-character YouTube id), a short `title`, `date`, and `group`: `talk`, `story`, `learn`, `move`, `music` or `draw`.
Never reuse an id.

`candidates.py --used videos.json "query" ...` lists videos of 1 to 10 minutes that play inside the app.
