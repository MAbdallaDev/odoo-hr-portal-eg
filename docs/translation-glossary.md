# Arabic translation glossary

The words the Arabic translation (`i18n/ar.po`) of every `hr_portal_eg*` addon must use, so that
every screen, message and PDF says the same thing the same way. Written before the translation
itself, which waits for a local Odoo: Odoo exports the exact terms (`.pot`), and the `ar.po` files
are then written from this glossary. Same approach as the author's `odoo-real-estate-eg` glossary.

## Rules

1. **Words of the Egyptian workplace** as HR departments and staff say them (إجازة، حضور، انصراف،
   عهدة), not literal translations.
2. **One English term, one Arabic term**, everywhere: a field, its column, its filter and the
   messages that name it.
3. **Employees and staff read the same words.** The portal may phrase a sentence more simply, but
   it names things as the Odoo backend screens do. Where Odoo's own Arabic translation of a native
   term is already good (Time Off: الإجازات), keep it.
4. **Formal and short**: Modern Standard Arabic for labels and messages, no dialect; buttons are
   imperative verbs (سجّل، أرسل، وافق، ارفض).
5. **Numbers and dates** follow the user's Odoo language settings; translations never write
   amounts, dates or distances into a sentence by hand (use placeholders `%s`/`%(name)s`).
6. **Direction**: templates use logical classes (`ms-*`, `me-*`, `text-start`); never put
   `left`/`right` in a translated string.
7. A term with several good translations is fixed here; the choice is final unless this file
   changes.

## Core terms

| English | Arabic | Notes |
|---|---|---|
| Employee Portal / ESS | بوابة الموظف | Menu and page title. "Self-service" alone: الخدمة الذاتية |
| Employee | الموظف | Screens stay gender-neutral |
| My Profile | ملفي الشخصي | Page, tile and item of the account menu |
| Password | كلمة المرور | Account menu |
| Log out | تسجيل الخروج | Account menu |
| My account | حسابي | Name of the round button of the header that opens the account menu |
| Language / Appearance | اللغة / المظهر | Account menu |
| Light / Dark / Auto | فاتح / داكن / تلقائي | The three choices of Appearance; Auto follows the device |
| Addresses / Connection & Security | العناوين / الاتصال والأمن | Account menu of a customer and of an employee without access, never cards for portal users (spec 018); the words of Odoo |
| Arabic Name | الاسم بالعربية | Field of an employee and of a work location, filled in by HR |
| Shown on Arabic portal pages. Empty: the normal name is shown. | يظهر في صفحات البوابة العربية. إذا كان فارغًا، يظهر الاسم العادي. | Help text of that field |
| Department | القسم | |
| Job position | الوظيفة | Job title shown to colleagues: المسمى الوظيفي |
| Manager / Direct manager | المدير / المدير المباشر | |
| HR officer / HR manager | مسؤول الموارد البشرية / مدير الموارد البشرية | |
| Company | الشركة | |
| Contract | العقد | Summary page: ملخص العقد |
| Contract start / end date | تاريخ بداية العقد / تاريخ نهاية العقد | |
| Contract type | نوع العقد | |
| Working schedule | جدول العمل | |
| Second schedule | جدول العمل الثاني | Between two allowed times: أو |
| Wage | الأجر | Shown only with the company setting; never on the dashboard |
| Portal access | الدخول إلى البوابة | "Grant access": منح الدخول، "Revoke access": سحب الدخول |
| Dashboard | الرئيسية (in a sentence: الصفحة الرئيسية) | Chosen over لوحة المعلومات: short, mobile tile |
| Service tile | خدمة | |
| HR (the department) | الموارد البشرية | "Please contact HR": تواصل مع الموارد البشرية |
| Administrator | مدير النظام | |
| Portal Employee / Officer / Manager (groups) | موظف البوابة / مسؤول البوابة / مدير البوابة | |
| Needs attention | يحتاج إلى متابعة | State of the portal access |
| Invitation email | دعوة بالبريد الإلكتروني | |
| Colleagues | الزملاء | |
| Trial period end | نهاية فترة الاختبار | |
| Active / Ended / Not started yet / Open-ended | ساري / منتهي / لم يبدأ بعد / غير محدد المدة | Status of the contract |
| Not set | غير محدد | |
| Not granted | غير ممنوح | State of the portal access |
| Monthly gross wage | الأجر الشهري الإجمالي | Only on the contract page and in its PDF |
| Employment contract details | بيانات عقد العمل | Title of the contract sheet |
| Parties / Employer | طرفا العقد / جهة العمل | Contract sheet |
| Contract period / Wage | مدة العقد / الأجر | Contract sheet |
| Date of issue | تاريخ الإصدار | Contract sheet |
| Download PDF | تحميل PDF | |
| Hours per week | ساعة في الأسبوع | After the number |

## Attendance and location

| English | Arabic | Notes |
|---|---|---|
| Attendance | الحضور والانصراف | The app/page name. Single record: سجل حضور |
| Check in | تسجيل الحضور | The page has one text for the button and the column. If they are split one day, button: سجّل حضورك |
| Check out | تسجيل الانصراف | As above; button: سجّل انصرافك |
| Checked in at | حضور الساعة | |
| Checked out at | انصراف الساعة | |
| Worked hours | ساعات العمل | |
| This week / This month | هذا الأسبوع / هذا الشهر | |
| Work location | موقع العمل | |
| Extra work locations | مواقع عمل إضافية | |
| Geofence | النطاق الجغرافي | Short: النطاق. Chosen over السياج الجغرافي (literal) |
| Radius (m) | نصف القطر (م) | |
| Maximum accuracy (m) | أقصى دقة مسموحة (م) | |
| Latitude / Longitude | خط العرض / خط الطول | |
| Accuracy | دقة الموقع | |
| Distance | المسافة | Placeholder: `%s` م |
| Current location | الموقع الحالي | |
| Allow location access | اسمح بالوصول إلى الموقع | Browser prompt; the page explains why |
| Outside the allowed area | خارج النطاق المسموح | |
| Location is not accurate enough | دقة الموقع غير كافية | |
| Location is out of date | الموقع قديم، حاول مرة أخرى | Stale position (over 120 s) |
| No work location is configured for you | لم يتم تحديد موقع عمل لك | |
| Home / Remote | المنزل / عن بُعد | `location_type = 'home'` |
| Office | المكتب | |
| Open attendance | حضور مفتوح | No check-out yet |
| Checked in since | حضور منذ | Card and page |
| Not checked in / Tap to check in | لم يتم تسجيل الحضور / اضغط لتسجيل الحضور | Card |
| Checked out at %(time)s | تم تسجيل الانصراف الساعة %(time)s | Card |
| Day off / Public holiday | يوم راحة / عطلة رسمية | Card; "Time off" there: إجازة |
| Check-in opens at / closed at | يبدأ / انتهى وقت تسجيل الحضور الساعة | |
| Missing check-out | انصراف غير مسجّل | Page and filter of HR |
| Several check-ins a day | تسجيل الحضور أكثر من مرة في اليوم | Setting |
| Attendance records | سجلات الحضور | |
| Today | اليوم | |
| Allowed locations | المواقع المسموحة | |
| This week / Last week | هذا الأسبوع / الأسبوع الماضي | |
| First week of %(month)s (to Fifth) | الأسبوع الأول من %(month)s | |
| Previous week / Next week | الأسبوع السابق / الأسبوع التالي | Names of the two buttons |
| No attendance | لا يوجد حضور | A day of work without a check-in |

## Time off

| English | Arabic | Notes |
|---|---|---|
| Time Off | الإجازات | Native Arabic term |
| Time off type | نوع الإجازة | |
| Time off request | طلب إجازة | |
| Annual leave | إجازة سنوية | Chosen over اعتيادية by the maintainer (spec 018, C-18) |
| Casual leave | إجازة عارضة | |
| Sick leave | إجازة مرضية | |
| Unpaid leave | إجازة بدون أجر | |
| Maternity leave | إجازة وضع | |
| Hajj leave | إجازة حج | |
| Bereavement leave | إجازة وفاة | |
| Allocation | رصيد الإجازات | Chosen over التخصيص: what employees say. "Allocation request": طلب رصيد |
| Balance / Remaining | الرصيد / المتبقي | |
| Taken | المستخدم | |
| From / To | من / إلى | |
| Duration (days / hours) | المدة (أيام / ساعات) | |
| Half day / Full day | نصف يوم / يوم كامل | |
| Authorization | إذن | Short absence in hours. "Request authorization": طلب إذن |
| Left this month | المتبقي لك هذا الشهر | Hours of authorizations; another month: المتبقي لك في %(month)s |
| Available balance | الرصيد المتاح | "Not needed": غير مطلوب |
| Reason | السبب | |
| Supporting document | مستند داعم | |
| Documents | المستندات | |
| Requested on | تاريخ الطلب | |
| Cancel request | إلغاء الطلب | |
| Withdraw (a pending request) | سحب الطلب | |
| Waiting for approval | في انتظار الموافقة | Under the number of pending requests |
| Leave length / Which half? | مدة الإجازة / أي نصف؟ | |
| Morning / Afternoon | صباحًا / مساءً | |
| Period | الفترة | |
| Half a day / 1 day / 2 days | نصف يوم / يوم واحد / يومان | Durations and balances |
| `%(few)s days` / `%(many)s days` / `%(amount)s days` | `%(few)s أيام` / `%(many)s يومًا` / `%(amount)s يوم` | 3 to 10 / 11 to 99 / every other number (G-L1-110) |
| Half an hour / 1 hour / 2 hours | نصف ساعة / ساعة واحدة / ساعتان | |
| `%(few)s hours` / `%(many)s hours` / `%(amount)s hours` | `%(few)s ساعات` / `%(many)s ساعة` / `%(amount)s ساعة` | The same rule; part of an hour is written 1:30 |
| Accrual plan | خطة استحقاق | |
| Mandatory working day | يوم عمل إلزامي | |

## Expenses

| English | Arabic | Notes |
|---|---|---|
| Expense | مصروف | Plural: المصروفات |
| Expense report | تقرير المصروفات | |
| Expense category / product | بند المصروف | |
| Amount / Total | المبلغ / الإجمالي | |
| Receipt | الإيصال | |
| Paid by employee | مدفوع من الموظف | Reimbursable |
| Paid by company | مدفوع من الشركة | |
| Reimbursed | تم الصرف | |
| Submit | أرسل | |

## Equipment, custody and maintenance

| English | Arabic | Notes |
|---|---|---|
| Equipment | المعدات | Single item: جهاز / معدة |
| Assets in custody / Custody | العهدة | Egyptian usage; "My custody": عهدتي |
| Serial number | الرقم التسلسلي | |
| Assigned on | تاريخ الاستلام | |
| Acknowledge receipt | تأكيد الاستلام | Custody acknowledgement: إقرار استلام العهدة |
| Acknowledged | تم التأكيد | |
| Return the item | إرجاع العهدة | |
| Maintenance request | طلب صيانة | |
| Problem description | وصف المشكلة | |
| Priority | الأولوية | |
| Borrow item | استعارة جهاز | Level 3 request type |
| Return date | تاريخ الإرجاع | |

## Requests, approvals and fulfilment

| English | Arabic | Notes |
|---|---|---|
| My Requests | طلباتي | |
| Request | الطلب | |
| Request catalog | كتالوج الطلبات | |
| Request type | نوع الطلب | |
| New request | طلب جديد | |
| Reference | الرقم المرجعي | |
| Status | الحالة | |
| Draft | مسودة | |
| Submitted | تم الإرسال | |
| Pending / Awaiting approval | قيد الموافقة | `portal_status = pending`; "In approval" uses the same word |
| Returned for correction | مُعاد للتعديل | `portal_status = returned`; button: أعد للتعديل. Message: "Returned for correction: please edit and send again" = تمت إعادة الطلب للتعديل، عدّله ثم أرسله مرة أخرى |
| Approved | تمت الموافقة | |
| Refused | مرفوض | |
| Cancelled | ملغي | |
| Done / Completed | مكتمل | |
| Approval | الموافقة | |
| Approval step | مرحلة الموافقة | |
| Approver | المسؤول عن الموافقة | |
| Approve / Refuse | وافق / ارفض | Buttons |
| Return to employee | أعد إلى الموظف | |
| Refusal reason | سبب الرفض | |
| Fulfilment | التنفيذ | "In fulfilment": قيد التنفيذ; chosen over الاستيفاء |
| Fulfilment team | فريق التنفيذ | |
| Mark as done | تم التنفيذ | |
| Attendance correction | تصحيح الحضور | Level 3 |
| Original / Requested time | الوقت الأصلي / الوقت المطلوب | |
| Overtime | عمل إضافي | Hours: ساعات العمل الإضافي |
| Attachment | مرفق | |
| Conversation | المحادثة | "Conversation with HR": المحادثة مع الموارد البشرية |
| Send message | أرسل الرسالة | |
| Message | رسالة | |
| Activity | نشاط | Native term |

## Settings and configuration (staff)

| English | Arabic | Notes |
|---|---|---|
| Employee Portal settings | إعدادات بوابة الموظف | |
| Show wage on the contract page | إظهار الأجر في صفحة العقد | |
| Location retention (days) | مدة الاحتفاظ ببيانات الموقع (أيام) | |
| Maximum upload size | الحد الأقصى لحجم الملف | |
| Eligibility | الفئات المسموح لها | Request type: all employees, departments, job positions |
| All employees | كل الموظفين | |
| Request type field: Required / Optional / Hidden | مطلوب / اختياري / مخفي | |

## Messages (style)

Error messages are full sentences that say what is wrong and what to do. Examples of the style:

| English | Arabic |
|---|---|
| You are outside the allowed area for check-in. | أنت خارج النطاق المسموح لتسجيل الحضور. |
| Your location is not accurate enough. Move to an open area and try again. | دقة موقعك غير كافية. انتقل إلى مكان مفتوح وحاول مرة أخرى. |
| This request was not found. | لم يتم العثور على هذا الطلب. |
| You do not have a portal employee profile. Contact HR. | ليس لديك ملف موظف على البوابة. تواصل مع الموارد البشرية. |
| The file is too large or its type is not allowed. | الملف كبير جدًا أو نوعه غير مسموح. |
| Your session expired: reload the page and try again. | انتهت صلاحية الصفحة: أعد تحميلها وحاول مرة أخرى. |
| Request sent. | تم إرسال الطلب. |

A missing or foreign record always gives the same "not found" page (HTTP 404), never a message that
reveals the record exists.

## Translated data

Some data has an Arabic text too. No machine translates it: a person writes it, and an empty one shows the normal text.

| Data | Who writes the Arabic | Where |
|---|---|---|
| Name of a person | HR | Field "Arabic Name" of the employee |
| Name of a work location | HR | Field "Arabic Name" of the work location |
| Name of a job position | HR | Odoo's translation button on the name of the job |
| Name of a department | HR | Odoo's translation button on the name of the department |
| Custom job title | Nobody: it is shown as HR wrote it, in both languages | Field "Job Title" of the employee |

## Not translated

- Codes and references (request numbers, serial numbers).
- Names of companies: they stay as they are on Arabic pages.
- Technical names: model and field names, route paths (`/my/ess/...`), error codes.
- Brand names: Odoo.
