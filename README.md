# SkillMizan | ميزان المهارات

نظام بيساعد طلاب الجامعة والخريجين يعرفوا مهاراتهم مناسبة لأنهي وظايف، وناقصهم إيه، ويبدأوا منين.

**جرّب الموقع:** https://skill-mizan.vercel.app

## التشغيل

```powershell
python -m venv $HOME\.venvs\skillmizan
```

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m app.main
```

وافتح http://localhost:8100

بعد أول تثبيت على Windows، ممكن تشغّله بملف `start.bat` على طول.

نموذج المعنى (حوالي 135MB) مش في Git. الأمر ده بينزّله من [Xenova/multilingual-e5-small](https://huggingface.co/Xenova/multilingual-e5-small) في `models/`. من غيره الموقع بيشتغل، بس من غير جزء "تشابه المعنى".

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe ml/get_model.py
```

## الملفات

| الملف | وظيفته |
|---|---|
| `app/parsing.py` | قراءة PDF وDOCX والأقسام وسنين الخبرة وفحص الجودة |
| `app/skills.py` | إيجاد المهارات، وحساب الدرجة الجزئية بينها |
| `app/matching.py` | درجة التوافق وأسبابها والمهارات الناقصة |
| `app/more_jobs.py` | الوظايف الإضافية في خانة البحث |
| `app/career.py` | درجة الاستعداد وخطة التعلم |
| `app/embed.py` | تشابه المعنى بنموذج multilingual-e5-small |
| `app/person.py` | فحص بيانات الزائر اللي بتيجي من متصفحه |
| `app/main.py` | الـ API والموقع |
| `ml/build_taxonomy.py` | قاموس المهارات وربطه بـ ESCO |
| `ml/fetch_data.py` | تنزيل بيانات Djinni (حوالي 380MB) |
| `ml/build_site_data.py` | طلب السوق والوظايف المستخدمة في الموقع |
| `ml/evaluate.py` | مقارنة 6 أنظمة وحساب هامش الثقة |
| `web/` | الموقع، عربي وإنجليزي، 3 صفحات: الرئيسية، ونتيجتي، والوظايف |

## الاختبارات

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m pip install -r requirements-dev.txt
```

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m unittest discover tests
```

## فرق النسخة دي عن الدراسة

| في الدراسة | هنا | السبب |
|---|---|---|
| React + Vite | HTML وJavaScript | Node مش موجود على الجهاز |
| PostgreSQL + pgvector | متصفح الزائر وNumPy | السيرفر مش بيحفظ بيانات حد، وبيانات الوظايف صغيرة |
| Login | من غير حساب | المهارات والدرجات في متصفح الزائر، ويقدر يمسحها |
| Azure وMLflow | Vercel | استضافة مجانية تكفي الموقع |

## المستندات

- [القرارات](docs/decisions.md)
- [خطة التقييم](docs/evaluation-plan.md)
- [الدراسة الكاملة](docs/study.md)

## مصادر البيانات

- الوظايف والسير الذاتية المجهولة: [وظايف Djinni](https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english) و[CVs Djinni](https://huggingface.co/datasets/lang-uk/recruitment-dataset-candidate-profiles-english). البيانات الخام مش في Git.
- المهارات: 49 مهارة مربوطة بتصنيف [ESCO](https://esco.ec.europa.eu/).

## حدود النتايج

الدرجة بتقيس التوافق مع نص الإعلان، ومش احتمال قبول. نتايج التقييم مبشّرة ومحتاجة تأكيد على بيانات جديدة، ولسه مفيش تقييم من ناس متخصصة ولا اختبار للعربي.
