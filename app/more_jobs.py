"""More job names people can type. The market numbers come from job posts whose title matches `title`.

id | English | Arabic | title pattern | other names people type | a practice project (English) | (Arabic)
These jobs are not part of the evaluation, unlike career.TRACKS.
"""
ROWS = r"""
frontend | Front-end Developer | مطور واجهات مواقع | front[- ]?end | web developer, ui developer, react developer, angular developer, vue, فرونت اند, مطور مواقع, مطور ويب | Rebuild a real site's main page: responsive, accessible and fast | ابني صفحة رئيسية لموقع حقيقي، تشتغل على الموبايل وتفتح بسرعة
fullstack | Full-stack Developer | مطور Full-stack | full[- ]?stack | web developer, software engineer, فول ستاك, مطور ويب, مهندس برمجيات | Online store with login, a database and an admin page | متجر إلكتروني بتسجيل دخول وقاعدة بيانات وصفحة إدارة
node | Node.js Developer | مطور Node.js | node | backend, باك اند, نود | Chat API with login and tests | API لمحادثات بتسجيل دخول واختبارات
dotnet | .NET Developer | مطور .NET | \.net\b|c# | c#, csharp, asp.net, backend, دوت نت, سي شارب | Clinic appointments API with ASP.NET and SQL Server | API لمواعيد عيادة بـ ASP.NET وSQL Server
php | PHP Developer | مطور PHP | php|laravel | laravel, backend, بي اتش بي, لارافيل | Blog with Laravel, roles and tests | مدونة بـ Laravel وصلاحيات واختبارات
wordpress | WordPress Developer | مطور WordPress | wordpress | ووردبريس, وردبريس | Small custom theme for a real shop | قالب صغير مخصص لمحل حقيقي
android | Android Developer | مطور Android | android | mobile developer, kotlin, اندرويد, مطور موبايل, تطبيقات | Habit tracker app that works offline | تطبيق لمتابعة العادات بيشتغل من غير نت
ios | iOS Developer | مطور iOS | \bios\b | mobile developer, swift, iphone, ايفون, مطور موبايل, تطبيقات | Expense tracker in SwiftUI | تطبيق مصاريف بـ SwiftUI
flutter | Flutter Developer | مطور Flutter | flutter | mobile developer, dart, فلاتر, مطور موبايل, تطبيقات | Delivery app screens connected to an API | شاشات تطبيق توصيل متوصلة بـ API
cpp_dev | C++ / Embedded Developer | مطور C++ وأنظمة مدمجة | c\+\+|embedded | embedded, firmware, امبيدد, سي بلس بلس | Sensor reader on a small board, with a clear README | قراءة حساس على لوحة صغيرة، مع شرح واضح
go_dev | Go Developer | مطور Go | golang|\bgo\b | golang, backend, جو لانج | URL shortener with Redis and tests | موقع لاختصار الروابط بـ Redis واختبارات
ruby_dev | Ruby Developer | مطور Ruby | ruby | rails, backend, روبي | Booking site with Rails | موقع حجوزات بـ Rails
game | Game Developer | مطور ألعاب | unity|unreal|game dev | unity, unreal, العاب, يونيتي | Small complete game with three levels | لعبة صغيرة كاملة من 3 مراحل
blockchain_dev | Blockchain Developer | مطور Blockchain | blockchain|solidity|web3 | solidity, web3, smart contracts, بلوك تشين | Token contract on a test network, with tests | عقد ذكي على شبكة تجريبية، ومعاه اختبارات
qa_auto | Test Automation Engineer | مهندس اختبار أوتوماتيك | \baqa\b|automation qa|qa automation|test automation | aqa, sdet, tester, اختبار, تستر | Automated tests for a public demo shop, run on every push | اختبارات أوتوماتيك لمتجر تجريبي بتشتغل مع كل تعديل
security | Cybersecurity Engineer | مهندس أمن سيبراني | security|penetration|\bsoc\b | cyber security, soc analyst, penetration tester, hacker, سايبر سيكيورتي, امن معلومات, اختبار اختراق | Report on a deliberately vulnerable practice app such as OWASP Juice Shop | تقرير عن تطبيق تدريبي فيه ثغرات مقصودة زي OWASP Juice Shop
sysadmin_job | System Administrator | مسؤول أنظمة وشبكات | system admin|sysadmin|network engineer|systems? engineer | network engineer, it, شبكات, مهندس شبكات, سيستم ادمن | Home lab: two Linux servers with backup and monitoring | معمل صغير: سيرفرين Linux بنسخ احتياطي ومراقبة
cloud_job | Cloud Engineer | مهندس Cloud | cloud (?:engineer|architect|developer)|infrastructure engineer|site reliability|aws (?:engineer|architect) | aws, azure, sre, كلاود, حوسبة سحابية | Three-tier app on a free cloud plan, written in Terraform | تطبيق على خطة Cloud مجانية ومكتوب بـ Terraform
dba | Database Developer | مطور قواعد بيانات | database|\bsql\b|\bdba\b | dba, sql developer, داتا بيز, قواعد بيانات | Design a database for a library, then speed up its slowest query | صمم قاعدة بيانات لمكتبة، وسرّع أبطأ استعلام
bi_dev | BI Developer | مطور تقارير BI | \bbi\b|business intelligence|tableau|power bi | business intelligence, power bi, reports, تقارير, باور بي اي | Data model and Power BI report for a public dataset | نموذج بيانات وتقرير Power BI لبيانات مفتوحة
support | Technical Support Engineer | مهندس دعم فني | support engineer|technical support|support specialist|help ?desk | help desk, it support, customer support, دعم فني, خدمة عملاء | Knowledge base of ten common problems and their fixes | دليل لعشر مشاكل متكررة وحلولها
project_manager | Project Manager | مدير مشروعات | project manager|project coordinator|delivery manager | pm, project coordinator, ادارة مشاريع, مدير مشاريع, منسق | Plan, risk list and budget for a student event | خطة ومخاطر وميزانية لفعالية طلابية
product_manager | Product Manager | مدير منتج | product (?:manager|owner) | product owner, po, برودكت, مالك منتج | Interview five users, then write a one-page product brief | اعمل مقابلات مع 5 مستخدمين واكتب ملخص منتج في صفحة
scrum | Scrum Master | سكرم ماستر | scrum master|agile coach | agile coach, اجايل | Run three sprints for a student team and record what changed | نظّم 3 Sprints لفريق طلاب واكتب اللي اتغير
uiux | UI/UX Designer | مصمم UI/UX | \bu[ix]\b.*design|product designer|web designer | product designer, web designer, مصمم مواقع, يو اكس, تجربة مستخدم | Redesign a local app after testing it with five people | أعد تصميم تطبيق محلي بعد تجربته مع 5 أشخاص
graphic | Graphic Designer | مصمم جرافيك | graphic design|motion design|marketing designer|illustrator | motion designer, جرافيك ديزاين, موشن, رسوم | Full identity for a small brand: logo, colours and five posts | هوية كاملة لبراند صغير: لوجو وألوان و5 بوستات
marketing | Digital Marketing Specialist | أخصائي تسويق رقمي | marketing|\bppc\b|\bsmm\b|media buyer|social media | digital marketing, social media, media buyer, ppc, ماركتنج, ماركتينج, سوشيال ميديا, تسويق الكتروني | One-month campaign plan with a budget and how you would measure it | خطة حملة لشهر بميزانية وطريقة قياس
seo_job | SEO Specialist | أخصائي SEO | \bseo\b|link build | search engine, سيو, محركات بحث | SEO review of a small site, with a list ordered by impact | مراجعة SEO لموقع صغير، وقايمة مرتبة حسب التأثير
content | Content Writer | كاتب محتوى | content (?:writer|manager|creator)|copywriter|technical writer|\beditor\b | copywriter, technical writer, كونتنت, كتابة محتوى, كاتب | Three articles for three audiences on one topic | 3 مقالات لـ 3 جماهير عن نفس الموضوع
hr | HR Specialist | أخصائي موارد بشرية | \bhr\b|people partner|human resources | human resources, people partner, اتش ار, شؤون عاملين | Onboarding plan for a new employee's first month | خطة لأول شهر لموظف جديد
recruiter_job | Recruiter | مسؤول توظيف | recruit|sourcer|talent acquisition | talent acquisition, sourcer, hr, تعيينات, ريكروتر | Hiring plan for one role: post, search terms and interview questions | خطة توظيف لوظيفة واحدة: الإعلان وكلمات البحث وأسئلة المقابلة
sales_job | Sales Specialist | أخصائي مبيعات | sales|business development|account manager | business development, account manager, سيلز, تطوير اعمال, بيع | Outreach plan for one product: ideal customer, messages and follow-up | خطة تواصل لمنتج واحد: العميل المناسب والرسايل والمتابعة
finance_job | Financial Analyst | محلل مالي | financ\w* (?:analyst|manager|controller|director|specialist)|accountant|\bcfo\b | accountant, accounting, محاسب, محاسبة, مالية | Three-year financial model for a small business | نموذج مالي لـ 3 سنين لمشروع صغير
"""

# Words that mean something else in these posts: "candidate database", "employee retention", "Google algorithms".
IGNORE = {"recruiter_job": {"databases", "git"}, "hr": {"databases", "product_analytics"}, "seo_job": {"algorithms"}}


def _parse():
    jobs, projects = {}, {}
    for line in ROWS.strip().splitlines():
        id_, en, ar, *title, words, project_en, project_ar = (p.strip() for p in line.split(" | "))
        jobs[id_] = {"en": en, "ar": ar, "title": title[0], "words": words}
        projects[id_] = [(project_en, project_ar)]
    return jobs, projects


JOBS, PROJECTS = _parse()
