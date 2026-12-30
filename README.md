# Employee Self-Service (ESS) HR Portal – Egypt, for Odoo 19

An **employee self-service (ESS) portal** for Odoo 19 Community. Employees sign in to the standard
Odoo portal and, from one area at `/my/ess`, see and request everything that concerns them:
profile, contract summary, geofenced attendance, time off, expenses, equipment in their custody,
maintenance requests, a catalog of configurable requests with multi-level approval, and a
conversation with HR about each request.

Employees need only a **portal user** linked to their `hr.employee` record; approvers (managers,
HR, finance, IT) keep working in the normal Odoo backend apps (Time Off, Expenses, Maintenance,
Attendances).

> **Status: level 1 is implemented (version 1.0.0, see the [changelog](CHANGELOG.md)).**
> One app to install, made of three addons: the portal with its dashboard, profile and contract pages, geofenced
> attendance, and time off, in English and Arabic, with a dark mode. Expenses, equipment, maintenance, the
> conversation with HR and the request catalog belong to levels 2 and 3, which exist as
> specifications only, some of them unfinished ([docs/README.md](docs/README.md#specifications)).
> The addons are not on the Odoo Apps Store yet.

| Addon | What it does |
|---|---|
| [`hr_portal_eg_suite`](hr_portal_eg_suite/README.rst) | **The app.** Install this one: it brings the three addons below. |
| [`hr_portal_eg`](hr_portal_eg/README.rst) | Portal access and groups, the dashboard `/my/ess`, profile, contract and department pages. |
| [`hr_portal_eg_attendance`](hr_portal_eg_attendance/README.rst) | Check in and check out with a geofence, on Odoo's own attendances. |
| [`hr_portal_eg_leave`](hr_portal_eg_leave/README.rst) | Balances, time off requests and short authorizations, on Odoo's own time off. |

- Platform: Odoo **19.0 Community** only (no Enterprise module in levels 1-3), Python 3.12,
  PostgreSQL 16.
- License: [LGPL-3](LICENSE). Author: Mostafa Abdallah.
- Target: a public, production-quality addon suite, free on the Odoo Apps Store.

## Levels, releases and specs

Levels 1-3 form one independent project that runs on Community, developed locally in WSL.

| Level | Release | Estimate | Addons |
|---|---|---|---|
| 1 | 1.0 | about 1 week | `hr_portal_eg`, `hr_portal_eg_attendance`, `hr_portal_eg_leave`, `hr_portal_eg_suite` |
| 2 | 1.1 | about 2 weeks | `hr_portal_eg_expense`, `hr_portal_eg_equipment` |
| 3 | 1.2 | about 2-3 weeks | `hr_portal_eg_request`, `hr_portal_eg_request_attendance`, `hr_portal_eg_request_equipment` |

| Spec | Title | Addon(s) | Level |
|---|---|---|---|
| [001](specs/001-project-foundation/) | Project foundation: repository, tooling, addon skeletons, demo data | all L1 skeletons, `hr_portal_eg` | 1 |
| [002](specs/002-portal-access/) | Portal access, security groups, portal shell | `hr_portal_eg` | 1 |
| [003](specs/003-profile-contract/) | Profile and contract summary | `hr_portal_eg` | 1 |
| [004](specs/004-geofenced-attendance/) | Work locations and geofenced attendance | `hr_portal_eg_attendance` | 1 |
| [005](specs/005-time-off/) | Time off | `hr_portal_eg_leave` | 1 |
| [006](specs/006-dashboard-release-1-0/) | Dashboard, translations, demo data, release 1.0 | all L1 addons | 1 |
| [018](specs/018-level-1-changes/) | Level 1 changes after the first use | all L1 addons | 1 |
| [007](specs/007-my-requests-center/) | My Requests center | `hr_portal_eg` + source addons | 2 |
| [008](specs/008-employee-chat/) | Employee-visible conversation with HR | `hr_portal_eg` + source addons | 2 |
| [009](specs/009-expenses/) | Expenses | `hr_portal_eg_expense` | 2 |
| [010](specs/010-equipment-maintenance/) | Equipment, custody acknowledgement, maintenance requests | `hr_portal_eg_equipment` | 2 |
| [011](specs/011-release-1-1/) | Release 1.1 | all L1-L2 addons | 2 |
| [012](specs/012-request-types/) | Request types (catalog configuration) | `hr_portal_eg_request` | 3 |
| [013](specs/013-request-submission/) | Request submission from the portal catalog | `hr_portal_eg_request` | 3 |
| [014](specs/014-approval-engine/) | Multi-level approval engine | `hr_portal_eg_request` | 3 |
| [015](specs/015-fulfilment-tracking/) | Fulfilment, tracking, conversation for catalog requests | `hr_portal_eg_request` | 3 |
| [016](specs/016-attendance-correction-overtime/) | Attendance correction and overtime request types | `hr_portal_eg_request_attendance` | 3 |
| [017](specs/017-borrow-items-release-1-2/) | Borrow item request type, release 1.2 | `hr_portal_eg_request_equipment` | 3 |

Levels 4 (Enterprise: payslips, documents, sign) and 5 (install on phone, automatic check-in,
notifications) are a future outline only, possible only with Odoo.sh; levels 1-3
never depend on them. See [docs/roadmap.md](docs/roadmap.md).

## How to navigate this repository

| Path | What it holds |
|---|---|
| [`docs/project-brief.md`](docs/project-brief.md) | The binding decisions: scope, addons, naming, security rules, frontend, geofence, catalog, extension points, demo personas. Read first. |
| [`.specify/memory/constitution.md`](.specify/memory/constitution.md) | The principles and security rules every spec, task and pull request must satisfy. |
| [`docs/README.md`](docs/README.md) | Index of all project documentation. |
| [`docs/architecture.md`](docs/architecture.md) | Addons, dependency graph, extension points with code skeletons, request flows, dashboard layout, multi-company, timezones, i18n/RTL. |
| [`docs/security-model.md`](docs/security-model.md) | Groups, per-model access and record rules, `sudo()` policy, threats and the tests that prove each mitigation. |
| [`docs/odoo19-reference.md`](docs/odoo19-reference.md) | Every native Odoo 19 element used, verified with `path:line` in the source. |
| [`docs/gaps/`](docs/gaps/) | Open decisions with ids, options and the default chosen. |
| [`specs/NNN-name/`](specs/) | One Spec Kit folder per feature: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`, `tasks.md`, `checklists/`. |
| [`AGENTS.md`](AGENTS.md) | Instructions for AI coding agents implementing this repository. |
| `hr_portal_eg*/` | The addons, at the repository root. Other documents write `addons/<addon>/` for the same folders. |

## How Spec Kit is used here

The repository was initialised with [Spec Kit](https://github.com/github/spec-kit) for Claude Code.
The specifications of level 1 are written and implemented; those of levels 2 and 3 are partly written.
For a complete specification the usual flow starts at implementation:

| Skill (in `.claude/skills/`) | Use it to |
|---|---|
| `/speckit-plan` | Regenerate or refine a spec's `plan.md` and design documents after the spec changes. |
| `/speckit-tasks` | Regenerate `tasks.md` from the plan after the design changes. |
| `/speckit-implement` | Execute `tasks.md` task by task (tests first), ticking each task. |
| `/speckit-analyze` | Check consistency between spec, plan and tasks before implementing. |
| `/speckit-checklist`, `/speckit-clarify` | Extra requirement checklists and clarification passes. |

The Spec Kit scripts find the current feature from the `SPECIFY_FEATURE_DIRECTORY` environment
variable or from `.specify/feature.json`. Point them at a spec before running a skill, for example:

```bash
export SPECIFY_FEATURE_DIRECTORY=specs/004-geofenced-attendance
```

## How an implementer starts

1. Set up the development environment in WSL Ubuntu 24.04:
   [docs/dev-environment.md](docs/dev-environment.md).
2. Read, in this order: the brief, the constitution, `docs/architecture.md`,
   `docs/security-model.md`, then the spec folder you are implementing.
3. Follow [docs/implementation-guide.md](docs/implementation-guide.md): take one task from
   `tasks.md`, write its test, implement, `make test`, `make lint`, tick the task, record gaps.
4. AI agents: follow [AGENTS.md](AGENTS.md).

Commands (`make help` lists them all): `make setup`, `make run` (port 8020), `make demo` (database
`hrp_demo` with the demo personas), `make demo-test` (tests of the demo data), `make test`,
`make coverage`, `make lint`, `make i18n` (translation catalogs), `make reinstall-check` (install,
uninstall and install again).

## License

[LGPL-3](LICENSE), the license of Odoo Community addons.

## ملخص بالعربي

ده مشروع بوابة خدمة ذاتية للموظفين (ESS) على أودو 19 كوميونيتي. الموظف بيدخل بحساب بوابة عادي
(portal) مربوط بسجل الموظف بتاعه، ومن صفحة واحدة `/my/ess` يشوف بياناته وملخص العقد، ويسجّل حضور
وانصراف بالموقع (جيوفنس)، ويطلب إجازة ومصروفات، ويشوف العُهد والأجهزة اللي معاه ويطلب صيانة، ومن
المستوى التالت يقدّم طلبات من كتالوج فيه موافقات على أكتر من مرحلة، ويكلم الـ HR على كل طلب.
المديرين والـ HR بيوافقوا من شاشات أودو العادية.

- **الحالة دلوقتي:** المستوى الأول خلص (إصدار 1.0.0) وفيه تلات إضافات شغالة: البوابة نفسها
  والداشبورد والبروفايل والعقد، والحضور بالموقع، والإجازات، بالعربي والإنجليزي، وفيها وضع داكن. المصروفات والعُهد
  والصيانة والمحادثة مع الـ HR وكتالوج الطلبات لسه مواصفات بس، وجزء منها لسه مكملش.
- **المستويات:** المستوى 1 (إصدار 1.0، حوالي أسبوع): الأساس والصلاحيات والبروفايل والعقد والحضور
  بالموقع والإجازات والداشبورد. المستوى 2 (1.1، حوالي أسبوعين): طلباتي والمحادثة مع الـ HR
  والمصروفات والعُهد والصيانة. المستوى 3 (1.2، حوالي 2-3 أسابيع): كتالوج الطلبات ومحرك الموافقات
  والتنفيذ وتصحيح الحضور والأوفر تايم واستعارة الأجهزة. المستويين 4 و5 محتاجين Odoo.sh وإنتربرايز
  ولسه متكتبوش.
- **أهم قاعدة:** الأمان أولًا. ممنوع أي صلاحية على `base.group_portal`، الموظف بيتجاب من الجلسة بس،
  وأي رقم سجل في اللينك لازم يتأكد إنه بتاع الموظف وإلا 404.
- **تبدأ منين:** اقرا `docs/project-brief.md` وبعدين الدستور `.specify/memory/constitution.md`
  وبعدين `docs/architecture.md` و`docs/security-model.md`، وبعدين مجلد المواصفة اللي هتشتغل عليها.
- **بيئة التطوير:** WSL Ubuntu 24.04، بورت 8020، قاعدة الديمو `hrp_demo`، والتفاصيل في
  `docs/dev-environment.md`.
- **الحاجات اللي لسه محتاجة قرار** متسجلة في `docs/gaps/` (زي إذن النشر،
  وإمكانية Odoo.sh، وموعد التجربة على بيانات حقيقية).
