# SkillMizan | ميزان المهارات

Upload your CV and find out how ready you are for a job, which skills you are missing, and what to learn first. The site works in Arabic and English.

**[Try it live](https://skill-mizan.vercel.app)** · [ملخص بالعربي](#ملخص-بالعربي)

![The home page: Mizo, the CV character, asks for your CV](docs/images/home.jpg)

## What it does

- **Reads your CV** (PDF or DOCX, Arabic or English) and lists your skills with the line that proves each one.
- **Scores your readiness** for 42 jobs, from Data Analyst to HR, using the skills real job posts ask for.
- **Compares you with a job post.** Paste its text or a link. LinkedIn posts have to be pasted as text.
- **Explains every point.** The parts add up to the score, so you can see where it came from.
- **Builds a learning plan** in the right order, based on your hours per week.

| Your result | A job post |
|---|---|
| ![Readiness score with skills you have and skills to work on](docs/images/result.jpg) | ![Match score for one job post](docs/images/job.jpg) |

## How the job match is scored

| Part | Points |
|---|---|
| Skills | 55 |
| Similarity in meaning | 20 |
| Years of experience | 15 |
| Education | 10 |

If a post doesn't mention a part, its points are shared among the others. Skills can earn partial credit:

| Your CV | The job asks for | Credit |
|---|---|---|
| Power BI | Power BI | 100% |
| A tool, such as PyTorch | Its field, Deep Learning | 70% |
| A close alternative | A similar tool | 50% |
| The field | One of its tools | 30% |

Similarity in meaning comes from [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), running on the CPU. It is left out for mostly Arabic text, because its scale was only measured on English.

## Does it work?

I ranked 50 jobs for each of 600 anonymous CVs. Ten of the 50 came from the same field as the CV, and a good system puts those first. Higher nDCG@10 is better, and random order scores about 0.20.

| System | nDCG@10 | 95% interval |
|---|---|---|
| Full-text embedding | 0.382 | 0.368–0.395 |
| Exact skill names | 0.409 | 0.393–0.425 |
| TF-IDF | 0.427 | 0.413–0.442 |
| Skill dictionary | 0.461 | 0.445–0.478 |
| Dictionary + partial credit | 0.478 | 0.461–0.495 |
| **Dictionary + partial credit + meaning (used here)** | **0.496** | 0.480–0.512 |

**Limits**

- The result is promising but needs confirming on new data. This was the fourth run on the same test, and the dictionary was extended from job posts that may overlap with it.
- The test asks "same field?", not "right for this person?". No specialists have rated the matches yet.
- Nine of the 42 jobs were tested. For software testing (QA), plain TF-IDF did better.
- Accuracy in Arabic has not been measured.
- The score is not your chance of being hired.

## Privacy

The CV is read once and not stored. Your skills and scores stay in your own browser, and you can delete them at any time.

## Run it on your computer

You need Python 3.11 or newer. These commands are for Windows PowerShell.

```powershell
git clone https://github.com/MarwaWaheed/SkillMizan.git
cd SkillMizan
python -m venv $HOME\.venvs\skillmizan
& $HOME\.venvs\skillmizan\Scripts\python.exe -m pip install -r requirements.txt
& $HOME\.venvs\skillmizan\Scripts\python.exe ml/get_model.py
& $HOME\.venvs\skillmizan\Scripts\python.exe -m app.main
```

Then open http://localhost:8100. Next time, just run `start.bat`.

`get_model.py` downloads the meaning model (about 135 MB). Without it the site still works, but scores leave out similarity in meaning.

To run the tests:

```powershell
& $HOME\.venvs\skillmizan\Scripts\python.exe -m pip install -r requirements-dev.txt
& $HOME\.venvs\skillmizan\Scripts\python.exe -m unittest discover tests
```

## Project structure

| Path | What is in it |
|---|---|
| `app/` | The FastAPI server: CV reading, skill finding, scoring and the learning plan |
| `web/` | The site, in plain HTML, CSS and JavaScript |
| `ml/` | Scripts that build the skill dictionary and job data, and run the evaluation |
| `data/` | The skill dictionary (203 skills), job demand and evaluation results |
| `tests/` | Tests for the scoring and the API |
| `docs/` | [Decisions](docs/decisions.md), [evaluation plan](docs/evaluation-plan.md) and [full study](docs/study.md), in Arabic |

**Built with** Python, FastAPI, NumPy, ONNX Runtime, pypdf, python-docx and JavaScript. Hosted on Vercel.

## Data sources

- Job posts and anonymous CVs: Djinni recruitment dataset, [jobs](https://huggingface.co/datasets/lang-uk/recruitment-dataset-job-descriptions-english) and [CVs](https://huggingface.co/datasets/lang-uk/recruitment-dataset-candidate-profiles-english). The raw data is not in this repository.
- Skills: 49 of the 203 are linked to the European [ESCO](https://esco.ec.europa.eu/) classification.

<div dir="rtl">

## ملخص بالعربي

مشروع جامعي اسمه **SkillMizan**، بيساعد الطلاب والخريجين يعرفوا هم جاهزين لأنهي شغل، وناقصهم إيه، ويبدأوا منين.

- ارفع الـ CV واختار وظيفة من 42 وظيفة، وهتشوف درجة استعدادك.
- الصق إعلان أو لينك وظيفة، وهتعرف مناسب ليك قد إيه، وكل نقطة جت منين.
- خد خطة تعلم مترتبة على حسب ساعاتك في الأسبوع.
- الـ CV مش بيتحفظ، ومهاراتك ودرجاتك بتفضل في متصفحك إنت.

الدرجة بتقيس التوافق، ومش احتمال قبول. النتايج مبشّرة ومحتاجة تأكيد على بيانات جديدة.

**[جرّب الموقع](https://skill-mizan.vercel.app)**

</div>

## Author

**Marwa Waheed** · [GitHub](https://github.com/MarwaWaheed)
