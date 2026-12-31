# Quickstart: dark mode by hand

All steps are `[MANUAL]` (tasks.md T006). Build the demo (`make demo DEMO_DB=hrp_dark_demo`), run it
(`make run DB=hrp_dark_demo ARGS="--http-port=8160 --gevent-port=8170"`) and log in as **mona** / **demo**.

| # | Step | Expected |
|---|---|---|
| 1 | Set the computer to dark, open `/my/ess` | Page, header, cards, tiles and footer are dark |
| 2 | Open every page of the tiles, then `/my` and Password in the menu | All dark and readable |
| 3 | Look at the header and the footer | The company and one round button; one line "© company · Powered by Odoo" |
| 4 | Open the menu, choose Light | The page turns light at once; the menu stays open and Light has the check mark |
| 5 | Change page, close the browser, open again | Still light, without a dark moment first |
| 6 | Choose Auto | The page follows the computer again |
| 7 | Use only the keyboard: Tab to the round button, Enter, Tab to Dark, Space, then Escape | A ring shows where you are; the page is dark; the menu closes |
| 8 | In the menu choose the other language | The same page in that language |
| 9 | Open the request form, choose a type, pick dates in the date picker | The fields, the choices and the picker are readable |
| 10 | Open a pending request and press Withdraw; then check in and press Check out | Both questions and their buttons are readable, and the page behind the second is dimmed |
| 11 | Download the contract as PDF; print the contract page | Both are light |
| 12 | Do steps 1 to 6 on a phone and in Arabic | The same; the menu fits, nothing is cut at the sides |
| 13 | Log in as **omar**, then **sara.customer** (password **demo**) | Light; the menu has Addresses, Connection & Security and Language, no Appearance |
| 14 | Log out and open the reset password page | The language is in the footer |
