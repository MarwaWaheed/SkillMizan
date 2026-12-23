# SkillMizan | ميزان المهارات

نظام بيساعد طلاب الجامعة والخريجين يعرفوا مهاراتهم مناسبة لأنهي وظايف، وناقصهم إيه، ويبدأوا منين.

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

نموذج المعنى (حوالي 118MB) مش في Git. نزّل الملفين `tokenizer.json` و`onnx/model_quantized.onnx` من [Xenova/multilingual-e5-small](https://huggingface.co/Xenova/multilingual-e5-small) وحطهم في `models/`. من غيرهم الموقع بيشتغل، بس من غير جزء "تشابه المعنى".

## الملفات

| الملف | وظيفته |
|---|---|
| `app/parsing.py` | قراءة PDF وDOCX والأقسام وسنين الخبرة وفحص الجودة |
| `app/skills.py` | إيجاد المهارات، وحساب الدرجة الجزئية بينها |
| `app/matching.py` | درجة التوافق وأسبابها والمهارات الناقصة |
| `app/more_jobs.py` | الوظايف الإضافية في خانة البحث |
| `app/career.py` | درجة الاستعداد وخطة التعلم |
| `app/embed.py` | تشابه المعنى بنموذج multilingual-e5-small |
| `app/store.py` | التخزين المحلي (SQLite) |
| `app/main.py` | الـ API والموقع |
| `ml/build_taxonomy.py` | قاموس المهارات وربطه بـ ESCO |
| `ml/fetch_data.py` | تنزيل بيانات Djinni (حوالي 380MB) |
| `ml/build_site_data.py` | طلب السوق والوظايف المستخدمة في الموقع |
| `ml/evaluate.py` | مقارنة 6 أنظمة وحساب هامش الثقة |
| `web/` | الموقع، عربي وإنجليزي، 3 صفحات: الرئيسية، ونتيجتي، والوظايف |

## الاختبارات

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m unittest discover tests
```

## فرق النسخة دي عن الدراسة

| في الدراسة | هنا | السبب |
|---|---|---|
| React + Vite | HTML وJavaScript | Node مش موجود على الجهاز |
| PostgreSQL + pgvector | SQLite وNumPy | Docker وPostgreSQL مش موجودين، والبيانات صغيرة |
| Login | Cookie على نفس الجهاز | نسخة محلية لشخص واحد |
| Azure وMLflow | لسه | مرحلة النشر |

## المستندات

- [القرارات](docs/decisions.md)
- [خطة التقييم](docs/evaluation-plan.md)
- [الدراسة الكاملة](docs/study.md)

## مصادر البيانات

- الوظايف والسير الذاتية المجهولة: [وظايف Djinni](https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english) و[CVs Djinni](https://huggingface.co/datasets/lang-uk/recruitment-dataset-candidate-profiles-english). البيانات الخام مش في Git.
- المهارات: 49 مهارة مربوطة بتصنيف [ESCO](https://esco.ec.europa.eu/).

## حدود النتايج

الدرجة بتقيس التوافق مع نص الإعلان، ومش احتمال قبول. نتايج التقييم مبشّرة ومحتاجة تأكيد على بيانات جديدة، ولسه مفيش تقييم من ناس متخصصة ولا اختبار للعربي.
