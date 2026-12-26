# Quickstart: dark mode by hand

All steps are `[MANUAL]` (tasks.md T006). Build the demo (`make demo DEMO_DB=hrp_dark_demo`), run it
(`make run DB=hrp_dark_demo ARGS="--http-port=8160 --gevent-port=8170"`) and log in as **mona** / **demo**.

| # | Step | Expected |
|---|---|---|
| 1 | Set the computer to dark, open `/my/ess` | Page, header, cards, tiles and footer are dark |
| 2 | Open every page of the tiles, then `/my` and Password in the menu | All dark and readable |
| 3 | Press the button with the sun in the header | The page turns light at once; the button shows a moon |
| 4 | Change page, close the browser, open again | Still light, without a dark moment first |
| 5 | Press it again, then use Tab only to reach it and press Space | Dark again; a purple ring shows where you are |
| 6 | Open the request form, choose a type, pick dates in the date picker | The fields, the choices and the picker are readable |
| 7 | Open a pending request and press Withdraw | The question and its button are readable |
| 8 | Download the contract as PDF; print the contract page | Both are light |
| 9 | Do steps 1 to 3 on a phone and in Arabic | The same; nothing is cut at the sides |
| 10 | Log in as **sara.customer** / **demo**, open `/my` | Light, no button |
