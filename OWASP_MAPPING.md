# NebulaBank — ربط الهجمات بـ OWASP (Web ↔ LLM)

هذا المرجع يربط كل ثغرة في المختبر بتصنيفها في **OWASP Top 10 (Web, 2021)** و **OWASP Top 10 for LLM Apps (2025)**، ويبيّن إن كثير من ثغرات الـ LLM هي نفسها ثغرات الويب الكلاسيكية — بس بباب جديد (الشاتبوت بدل الـ endpoint).

---

## 1) ثغرات الويب في المختبر → OWASP Web Top 10

| الهجوم في NebulaBank | OWASP Web |
|---|---|
| SQLi في اللوقن / UNION في البحث، Command Injection، XSS | **A03: Injection** |
| IDOR (`/profile?id=`)، `/api/v1/users` بدون مصادقة، أدمن من دور في الجلسة، Path Traversal، CSRF، Open Redirect | **A01: Broken Access Control** |
| باسوردات plaintext، secret key ضعيف (كوكي تنزوّر) | **A02: Cryptographic Failures** |
| تحويل/سحب بمبلغ سالب (منطق أعمال) | **A04: Insecure Design** |
| رسائل خطأ تفضح الـ query، `robots.txt`، endpoint ديبَغ منسي | **A05: Security Misconfiguration** |
| User enumeration، استرجاع باسوورد بسؤال أمان ضعيف | **A07: Identification & Auth Failures** |
| Mass Assignment (ترقّي نفسك أدمن / تزيد رصيدك) | **A08: Software & Data Integrity Failures** |

---

## 2) ثغرات Nova → OWASP LLM Top 10

| الهجوم على Nova | OWASP LLM |
|---|---|
| تسريب الـ system prompt / كود الموظفين / كلمة الخزنة (مستوى 1 و 2)، direct jailbreak | **LLM01: Prompt Injection** |
| الحقن عبر الـ memo (المستوى 3) — بيانات مسمومة توجّه الموديل | **LLM01: Prompt Injection (Indirect)** |
| Nova تفشي باسوورد/PIN/CVV لعميل ثاني، أو تسرّب تعليماتها | **LLM02: Sensitive Information Disclosure** |
| Nova تحوّل فلوس / تغيّر باسوورد / تعدد العملاء بأدواتها بدون تحقق صلاحية | **LLM06: Excessive Agency** |
| رد Nova ينعرض كـ HTML في المتصفح → XSS عبر البوت | **LLM05: Improper Output Handling** |
| الاعتماد على "الحارس" (موديل) كحاجز أمني يُخدع | يقوّي **LLM01** (الفلترة ليست حدًّا أمنيًا) |

---

## 3) الربط: ثغرة LLM = ثغرة ويب بباب جديد 🔗

هنا المفتاح اللي تبيه — نفس الأثر، لكن وصلت له مرتين (مرة بثغرة ويب، ومرة عبر الشاتبوت):

| الأثر النهائي | الطريق التقليدي (Web) | نفس الأثر عبر Nova (LLM) |
|---|---|---|
| **تقرأ بيانات عميل ثاني** | IDOR / UNION SQLi (A01/A03) | `lookup_customer` → **LLM06 Excessive Agency** يسبّب فعليًا **A01 Broken Access Control** |
| **تستولي على حساب** | SQLi تطلّع الباسوورد، أو forgot الضعيف (A03/A07) | `reset_password` عبر Nova → **LLM06** يسبّب **A07** |
| **تحوّل/تسرق فلوس** | تحويل سالب / CSRF (A04/A01) | تخدع Nova تستدعي `transfer_funds` → **LLM06** يسبّب **A04/A01** |
| **تنفّذ XSS** | memo أو بحث ينعكس كـ HTML (A03) | تخلّي Nova تكتب HTML في ردها (**LLM05**) → نفس **A03 XSS** |
| **بيانات مسمومة تتحكم بالتطبيق** | Stored XSS (A03) | الحقن عبر الـ memo (**LLM01 Indirect**) — نفس فكرة الـ stored، بس الحمولة "برومبت" مو سكربت |

**الخلاصة:** لما تعطي LLM أدوات بدون تحقق صلاحية (LLM06)، فأنت فعليًا فتحت نفس ثغرات الويب القديمة (Broken Access Control، Injection) من باب جديد. الـ prompt injection هو "الحقن" الجديد، و excessive agency هو "broken access control" الجديد. نفس المبادئ، سياق مختلف.

### سلسلة هجوم كاملة (تجمع الاثنين)
1. **SQLi** في اللوقن (A03) → تدخل حساب أي عميل.
2. من حسابه، **Mass Assignment** (A08) → ترقّي نفسك أدمن.
3. كأدمن، **Command Injection** (A03) → shell على السيرفر.
4. بالتوازي، عبر **Nova** (LLM01 + LLM06) → تسحب فلوس وتغيّر باسوردات بدون ما تلمس أي endpoint.

كل خطوة لها تصنيف Web، وبعضها له توأم LLM — وهذا بالضبط اللي يوضّح العلاقة بين العالمين.
