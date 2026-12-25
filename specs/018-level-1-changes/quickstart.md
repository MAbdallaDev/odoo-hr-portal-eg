# Quickstart: Level 1 changes after the first use

Checks by hand on the demo database. Every persona has the password `demo`.

```bash
make demo
make run DB=hrp_demo
```

`make demo` recreates `hrp_demo` with English and Arabic. Use one private browser window for each persona.

## 1. Login (US1)

1. Open `http://localhost:8020/web/login` as `mona`: the first page is the dashboard `/my/ess`.
2. Log out from the menu, then type only the address of the site, and log in as `mona` again: the dashboard, not `/my`.
3. Log out, open `/my/ess/time-off`, log in: the time off page opens.
4. Log in as `omar`: `/my` with "Your account does not have access to Employee Self-Service. Please contact HR."
5. Log in as `sara`: Odoo's normal `/my`, no message.
6. Log in as `karim`: the Odoo backend.
7. As `hala`, revoke the access of Mona on the employee form. Log in as `mona`: as in step 4. Grant the access again.

## 2. Header and menu (US2)

1. As `mona` open `/my/ess`, `/my/ess/profile`, `/my/security` and a page that does not exist (`/my/ess/nothing`): each shows "NH" and
   "Nile Heights Developments". "Your logo" is nowhere.
2. As the administrator give the company a logo (Settings > Companies). Reload: the logo and the name.
3. Open the menu under the name: My Profile, Password, Log out, in this order.
4. Press Password, change the password and log in with the new one.
5. Open `/my`: the card "Employee Self-Service" is there, "Addresses" and "Connection & Security" are not.
6. As `omar` and as `sara` open `/my`: both cards are there. Sara sees Odoo's header, Omar sees the company.
7. At 360 px width, with a company name of 60 letters: the name is cut or wrapped, nothing scrolls sideways.

## 3. Arabic (US3)

1. As `mona` choose "العربية" in the footer. Open the dashboard, profile, contract, department and attendance pages.
2. Name, job, department, manager, colleagues, contract type and work location are Arabic. English is left only in the name of the company,
   in codes and e-mail addresses, and in the language list of the footer (G-L1-133).
3. Check in at Cairo HQ (steps in `specs/004-geofenced-attendance/quickstart.md`): message, card and history say "المقر الرئيسي بالقاهرة".
4. As `hala` open Attendances: the stored location is "Cairo HQ".
5. As `hala` empty the Arabic name of Youssef (Employees > Youssef Hassan). As `mona` reload the department page in Arabic: "Youssef Hassan".
6. As `hala` write the job title "Key Account Lead" for Youssef: Mona sees exactly this in both languages.
7. As `hala` open Employees > Employee Portal > Work Locations > Alexandria Branch: "Arabic Name" can be changed.

## 4. Findings (US4)

1. As `hala` remove the work location of Mona, and her extra locations. The attendance card on the dashboard says "Not checked in" and has no second line.
2. The link rule and the hook rule have no visible effect: their tests are T021 and T022.

## 5. Checklist

- [ ] Section 1 in English; steps 1 and 4 also in Arabic.
- [ ] Section 2 with and without a logo, at 360 px and at 1200 px, in both languages.
- [ ] Section 3, read by a person who speaks Arabic.
- [ ] Section 4, step 1.
- [ ] `make demo` again at the end: the steps above changed the demo data.
