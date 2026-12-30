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

1. As `mona` open `/my/ess`, `/my/ess/profile`, `/my/security` and a page that does not exist (`/my/ess/nothing`): each shows the wave
   logo and "Nile Heights Developments". "Your logo" is nowhere.
2. As the administrator remove the logo of the company (Settings > Companies). Reload: "NH" and the name. Put the logo back.
3. Open the menu under the name: My Profile, Password, Log out, in this order.
4. Press Password, change the password and log in with the new one.
5. Open `/my`: the card "Employee Self-Service" is there, "Addresses" and "Connection & Security" are not.
6. As `omar` and as `sara.customer` open `/my`: the logo and the name of the company, and no such cards. The menu under the name: My Account, Addresses,
   Connection & Security, Logout; each one opens. In Arabic Omar's name is عمر نبيل, Sara's stays as typed. The block with their data, at the side and in the
   menu of the phone, shows the same name and no "Edit information". Sara still changes her address with "Addresses". As administrator the link is there.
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

## 5. Second round (US5 to US7)

1. As `mostafa`, in Arabic: the dashboard shows job and department in one line, the company below them. My Contract: the first row is الأحد.
2. Time Off: three balances, 14 يومًا, 7 أيام and 8 ساعات (إذن). The form offers seven types: سنوية, عارضة, مرضية, بدون أجر, وضع, حج, وفاة. The authorization is إذن.
3. Request an authorization for next Sunday, 09:00 to 11:00: the list says ساعتان. Then ask for annual leave on that Sunday: the message names the
   authorization with its date, hours and قيد الموافقة.
4. Ask for half a day of unpaid leave: the preview and the list say نصف يوم. Switch to English: "Half a day".
5. Attendance: the allowed locations are Cairo HQ and Minya. In Minya, or with the sensor on 28.1099, 30.7503, check-in works.

## 6. The contract as a sheet and a PDF (US8)

1. As `mona`, in Arabic: My Contract shows one sheet with four numbered parts, no wage, and the note at the bottom. At 360 px nothing scrolls sideways.
2. Press تحميل PDF: the file `contract-details-<date>.pdf` opens with the same text; the hours read 08:00 - 16:00 from left to right, letters are joined.
3. As administrator switch on "Show wage" for Nile Heights Developments: page and PDF get خامسًا: الأجر. Switch it off again: it is gone from both.
4. Switch the page to English and download again: the PDF is English.
5. As `youssef` open `/my/ess/contract/pdf`: his own. As `sara.customer` and `omar`: back to `/my`. Without a login: the login page.
6. As `mona` open `/report/pdf/hr_portal_eg.report_hpe_contract/1`: an error page, no contract.

## 7. Attendance rules (US9 to US11)

Mona and Mostafa work Sunday to Thursday, 08:00 to 16:00, on Sunday and Thursday also 10:00 to 18:00: check-in is possible from 07:00 to 16:00, on Sunday and Thursday until 18:00.
**To try it on a Friday or at night**: as administrator, Employees > the employee > Working Hours: "Demo: every day, any time". **To try it again on the same day**: delete the
attendance in Attendances, or switch on Settings > Employee Portal > Several check-ins a day.

1. As `mostafa` check in, then press Check out: the question appears. Press Escape: nothing happened. Press Check out with the Tab and Enter keys, then again and confirm: checked out. The
   page has no button now and says why; so does the card of the dashboard.
2. The same in Arabic and at 360 px: both buttons can be reached with the thumb.
3. As administrator set the working hours to begin more than an hour from now: "Check-in opens at ...". Set them to end before now: "Check-in closed at ...".
4. Create a public holiday for today (Time Off > Configuration > Public Holidays): "Today is a public holiday". Delete it.
5. As administrator create an attendance of Mona for yesterday without a check-out. As `mona`: "You did not check out on ...", and the button says Check in. Check in.
   In Attendances, filter "Missing check-out": yesterday, red, no hours. Type the real time: the filter is empty and Mona's message is gone.
6. History: this week with a line for every day; the two round buttons, or a swipe, show the weeks back to last month.
7. With "Demo: every day, any time": check in shortly before midnight and check out after it: both work, and the day has its hours.
8. In the company of real use: if Odoo counts extra hours, set "Extra Hours Validation" to "Approved by Manager".

## 8. Authorizations with a quota (US12)

**Try it.** In the demo each employee with access has 8 paid hours a month, at most 3 at a time, apart from annual leave.

1. As `mona` request an authorization of 3 hours on a working day of this month. The form says "Left this month: 8 hours."; after sending: "Your authorization request was submitted. Left this
   month: 5 hours.", and the page of the request says the same. In Arabic: "تم إرسال طلب الإذن. المتبقي لك هذا الشهر: 5 ساعات."
2. Choose a date of next month on the form: the text names that month. Choose a date of last month: the text is gone.
3. Send more until 1 or 2 hours are left, then ask for 3: nothing is created, and the message says what is left and that she can request time off instead.
4. Withdraw one request: "Your authorization request was withdrawn.", and its hours are back.

**Set it up in a real company** (HR, a Time Off administrator). Odoo counts; the portal has no number of its own. `TestAuthorizationQuota.test_setup_of_the_quickstart` does these
steps with Odoo's own forms.

1. Time Off > Configuration > Time Off Types > the authorization type: tick "Requires allocation". Keep "Duration Type" on Hours.
2. Time Off > Configuration > Accrual Plans > New: a title, and leave "At the end of the accrual period". "Create a milestone": 8 Hours, Monthly, on day 1. Tick "Define a balance cap?" and
   enter 8. The cap is what takes unused hours away: each month begins with 8, never more. Do not choose "At the start of the accrual period": there Odoo carries unused hours over.
3. One employee: Time Off > Management > Allocations > New: the employee, the type, "Accrual Allocation", the plan. **The start date is the first day of the month before** the first month
   with a quota, because the hours arrive when a month ends: for January choose 1 December. Leave the end date empty and approve.
4. Many employees: in the same list "New Group Allocation": By Employee, By Company, By Department or By Employee Tag, the same type, plan and start date; leave "Allocation" on 0.
5. A new employee: step 3 with the first day of the month before they start.
6. Other numbers: change the milestone, the hours **and** the cap. The hours already given stay until the next month. The longest single authorization is in Settings > Employee Portal.
7. Answer every request before the month ends. Odoo gives back only approved time: a request that is still pending on the 1st also takes its hours from the new month (G-L1-146).

## 9. Checklist

- [ ] Section 1 in English; steps 1 and 4 also in Arabic.
- [ ] Section 2 with and without a logo, at 360 px and at 1200 px, in both languages.
- [ ] Section 3, read by a person who speaks Arabic.
- [ ] Section 4, step 1.
- [ ] Section 5 in both languages.
- [ ] Section 7 in both languages, and once with the keyboard only.
- [ ] Section 8, "Try it", in both languages.
- [ ] `make demo` again at the end: the steps above changed the demo data.
