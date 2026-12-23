"""Build data/taxonomy.json: our curated skills, linked to ESCO when a label matches exactly.

One line per skill:
id | English name | Arabic name | aliases | parents (broader skills) | group (close alternatives) | learn first | hours | resource

Run: python ml/build_taxonomy.py
"""
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).parents[1] / "data"
SKILLS = """
programming | Programming | البرمجة | coding | | | | 40 |
python | Python | بايثون | python3 | programming | language | | 60 | https://docs.python.org/3/tutorial/
r | R | لغة R | r language, rstudio, r programming | programming | language | | 40 | https://r4ds.hadley.nz/
java | Java | جافا | | programming | language | | 80 | https://dev.java/learn/
javascript | JavaScript | جافاسكريبت | js, es6, ecmascript | programming | language | | 60 | https://developer.mozilla.org/en-US/docs/Learn_web_development
scala | Scala | سكالا | | programming | language | | 60 | https://docs.scala-lang.org/
cpp | C++ | سي بلس بلس | cpp | programming | language | | 80 | https://www.learncpp.com/
golang | Go | لغة Go | golang | programming | language | | 40 | https://go.dev/tour/
bash | Bash | باش | shell scripting, bash scripting, shell script | programming | | linux | 10 | https://www.gnu.org/software/bash/manual/
sql | SQL | لغة SQL | t-sql, tsql, pl/sql, sql queries, structured query language | databases | | | 25 | https://www.kaggle.com/learn/intro-to-sql
databases | Databases | قواعد البيانات | database, rdbms, relational databases, dbms | | | | 30 |
postgresql | PostgreSQL | بوستجريس | postgres, psql, postgre | sql, databases | sqldb | sql | 15 | https://www.postgresql.org/docs/current/tutorial.html
mysql | MySQL | ماي إس كيو إل | mariadb | sql, databases | sqldb | sql | 12 | https://dev.mysql.com/doc/refman/8.4/en/tutorial.html
sqlserver | SQL Server | إس كيو إل سيرفر | mssql, ms sql, microsoft sql server | sql, databases | sqldb | sql | 15 | https://learn.microsoft.com/en-us/sql/sql-server/
oracle | Oracle Database | أوراكل | oracle db, oracle | sql, databases | sqldb | sql | 20 | https://docs.oracle.com/en/database/
nosql | NoSQL | قواعد NoSQL | no-sql | databases | | databases | 10 |
mongodb | MongoDB | مونجو دي بي | mongo | nosql, databases | nosqldb | databases | 12 | https://learn.mongodb.com/
redis | Redis | ريديس | | nosql, databases | nosqldb | databases | 8 | https://redis.io/learn/
elasticsearch | Elasticsearch | إلاستيك سيرش | elastic search, elk | nosql, databases | nosqldb | databases | 15 | https://www.elastic.co/docs
statistics | Statistics | الإحصاء | statistical analysis, statistical methods, statistical modeling, mathematical statistics, probability | | | | 40 | https://www.khanacademy.org/math/statistics-probability
hypothesis | Hypothesis Testing | اختبار الفروض | statistical tests, significance testing, a/b testing, ab testing, a/b tests, ab tests, a/b test | statistics | | statistics | 12 | https://www.khanacademy.org/math/statistics-probability
math | Mathematics | الرياضيات | maths, linear algebra, calculus | | | | 50 | https://www.khanacademy.org/math/linear-algebra
excel | Excel | إكسل | ms excel, microsoft excel, google sheets, spreadsheets | data_analysis | | | 15 | https://support.microsoft.com/en-us/excel
data_analysis | Data Analysis | تحليل البيانات | data analytics, analyze data, analysing data, analyzing data, analysis of data, exploratory data analysis, eda | | | | 30 | https://www.kaggle.com/learn/pandas
data_cleaning | Data Cleaning | تنظيف البيانات | data preprocessing, data wrangling, data preparation, data quality | data_analysis | | pandas | 10 | https://www.kaggle.com/learn/data-cleaning
pandas | pandas | مكتبة pandas | | python, data_analysis | | python | 15 | https://pandas.pydata.org/docs/getting_started/
numpy | NumPy | مكتبة NumPy | | python | | python | 8 | https://numpy.org/doc/stable/user/absolute_beginners.html
data_viz | Data Visualization | عرض البيانات بصريًا | data visualisation, dashboards, dashboard, visualization, visualisation | data_analysis | | | 15 | https://www.kaggle.com/learn/data-visualization
tableau | Tableau | تابلوه | | data_viz, bi | bitool | data_viz | 15 | https://www.tableau.com/learn/training
powerbi | Power BI | باور بي آي | powerbi, power-bi, dax | data_viz, bi | bitool | data_viz | 15 | https://learn.microsoft.com/en-us/training/powerplatform/power-bi
looker | Looker | لوكر | looker studio, google data studio, data studio | data_viz, bi | bitool | data_viz | 10 | https://cloud.google.com/looker/docs
matplotlib | Matplotlib | مكتبة Matplotlib | seaborn, plotly | python, data_viz | | python | 8 | https://matplotlib.org/stable/tutorials/
bi | Business Intelligence | ذكاء الأعمال | bi tools, bi | data_analysis | | data_analysis | 15 |
ga | Google Analytics | جوجل أناليتكس | ga4 | product_analytics | webanalytics | | 8 | https://developers.google.com/analytics
amplitude | Amplitude | أمبليتيود | mixpanel, firebase analytics | product_analytics | webanalytics | | 6 | https://academy.amplitude.com/
product_analytics | Product Analytics | تحليلات المنتج | product metrics, retention, funnel, funnels, cohort analysis, web analytics | data_analysis | | data_analysis | 12 |
ml | Machine Learning | تعلم الآلة | machine-learning, ml, ml models, predictive modeling, predictive models, machine learning algorithms | | | python, statistics | 60 | https://developers.google.com/machine-learning/crash-course
sklearn | Scikit-learn | مكتبة Scikit-learn | scikit learn, sklearn, scikit, سايكت ليرن | ml, python | | python, ml | 15 | https://scikit-learn.org/stable/getting_started.html
xgboost | XGBoost | مكتبة XGBoost | lightgbm, catboost, gradient boosting | ml, python | | sklearn | 8 | https://xgboost.readthedocs.io/en/stable/get_started.html
dl | Deep Learning | التعلم العميق | deep-learning, neural networks, neural network, cnn, rnn, transformers | ml | | ml | 50 | https://d2l.ai/
pytorch | PyTorch | باي تورش | torch | dl, python | dlframework | dl | 25 | https://docs.pytorch.org/tutorials/beginner/basics/intro.html
tensorflow | TensorFlow | تنسور فلو | tensor flow | dl, python | dlframework | dl | 25 | https://www.tensorflow.org/tutorials
keras | Keras | كيراس | | dl, python | dlframework | dl | 12 | https://keras.io/getting_started/
nlp | Natural Language Processing | معالجة اللغة الطبيعية | nlp, text mining, bert, spacy, nltk | ml | | ml | 40 | https://huggingface.co/learn/nlp-course
cv | Computer Vision | الرؤية الحاسوبية | image processing, image recognition, object detection | ml | | dl | 40 | https://docs.opencv.org/4.x/d9/df8/tutorial_root.html
opencv | OpenCV | أوبن سي في | open cv | cv, python | | cv | 15 | https://docs.opencv.org/4.x/d9/df8/tutorial_root.html
llm | Large Language Models | نماذج اللغة الكبيرة | llm, llms, generative ai, langchain, gpt | nlp | | nlp | 25 | https://huggingface.co/learn/llm-course
recsys | Recommender Systems | أنظمة الترشيح | recommendation systems, recommendation engine, recommendation system, recommender system | ml | | ml | 20 | https://developers.google.com/machine-learning/recommendation
timeseries | Time Series | السلاسل الزمنية | time-series, forecasting | statistics | | statistics | 15 | https://www.kaggle.com/learn/time-series
mlops | MLOps | عمليات تعلم الآلة | ml ops, model deployment, mlflow, kubeflow, sagemaker | | | ml, docker | 30 | https://mlflow.org/docs/latest/
bigdata | Big Data | البيانات الضخمة | big-data, hadoop, hive, hdfs | | | | 30 | https://spark.apache.org/docs/latest/quick-start.html
spark | Apache Spark | أباتشي سبارك | spark, pyspark, databricks | bigdata | | python, sql | 25 | https://spark.apache.org/docs/latest/quick-start.html
airflow | Apache Airflow | أباتشي إير فلو | airflow | etl | | python, etl | 12 | https://airflow.apache.org/docs/
etl | ETL | استخراج وتحويل البيانات | elt, data pipelines, data pipeline, etl processes | | | sql | 15 | https://airflow.apache.org/docs/
dwh | Data Warehousing | مستودعات البيانات | data warehouse, data warehouses, data lake, dwh, snowflake, bigquery, redshift | databases | | sql | 20 | https://cloud.google.com/bigquery/docs
kafka | Apache Kafka | أباتشي كافكا | kafka | message_queues | broker | | 15 | https://kafka.apache.org/documentation/
rabbitmq | RabbitMQ | رابيت إم كيو | rabbit mq | message_queues | broker | | 8 | https://www.rabbitmq.com/tutorials
message_queues | Message Queues | طوابير الرسائل | message broker, message brokers, message queue | | | backend | 8 |
backend | Backend Development | تطوير الـ Backend | back-end, back end, server-side, backend developer | programming | | programming | 40 |
django | Django | جانجو | drf, django rest framework | python, backend, webframework | pyweb | python | 30 | https://docs.djangoproject.com/en/stable/intro/tutorial01/
flask | Flask | فلاسك | | python, backend, webframework | pyweb | python | 12 | https://flask.palletsprojects.com/en/stable/tutorial/
fastapi | FastAPI | فاست إيه بي آي | fast api, aiohttp | python, backend, webframework | pyweb | python | 12 | https://fastapi.tiangolo.com/tutorial/
webframework | Web Frameworks | أطر الويب | web framework | backend | | programming | 15 |
rest | REST APIs | واجهات REST | rest api, restful, rest, restful api, restful apis, api development, web services | backend | apistyle | backend | 10 | https://developer.mozilla.org/en-US/docs/Glossary/REST
graphql | GraphQL | جراف كيو إل | | backend | apistyle | rest | 10 | https://graphql.org/learn/
microservices | Microservices | الخدمات المصغرة | micro-services, microservice, microservice architecture | backend | | rest, docker | 20 | https://microservices.io/
orm | ORM | ربط الكائنات بقواعد البيانات | sqlalchemy, django orm | databases | | sql | 6 | https://docs.sqlalchemy.org/en/20/tutorial/
celery | Celery | سيليري | | python, message_queues | | python | 6 | https://docs.celeryq.dev/en/stable/getting-started/
asyncio | Async Programming | البرمجة غير المتزامنة | asyncio, asynchronous programming, async | programming | | python | 10 | https://docs.python.org/3/library/asyncio.html
algorithms | Algorithms and Data Structures | الخوارزميات وهياكل البيانات | algorithms, data structures | | | programming | 40 | https://www.khanacademy.org/computing/computer-science/algorithms
oop | Object-Oriented Programming | البرمجة كائنية التوجه | oop, object oriented programming, object oriented, design patterns, solid principles | programming | | programming | 15 | https://docs.python.org/3/tutorial/classes.html
testing | Software Testing | اختبار البرمجيات | unit testing, unit tests, unit test, tdd, integration tests, integration testing, quality assurance | | | programming | 12 | https://docs.pytest.org/en/stable/getting-started.html
git | Git | جيت | github, gitlab, bitbucket, version control | | | | 8 | https://git-scm.com/book/en/v2
linux | Linux | لينكس | unix, ubuntu | | | | 15 | https://linuxjourney.com/
docker | Docker | دوكر | docker-compose, docker compose, containerization | containers | | linux | 12 | https://docs.docker.com/get-started/
containers | Containers | الحاويات | container | | | linux | 8 |
kubernetes | Kubernetes | كوبرنيتس | k8s, helm | containers | | docker | 30 | https://kubernetes.io/docs/tutorials/
cicd | CI/CD | التكامل والنشر المستمر | ci cd, continuous integration, jenkins, github actions, gitlab ci | | | git | 12 | https://docs.github.com/en/actions
cloud | Cloud Computing | الحوسبة السحابية | cloud services, cloud platforms, cloud infrastructure | | | | 20 |
aws | AWS | أمازون AWS | amazon web services, ec2, s3 | cloud | cloudprovider | | 25 | https://skillbuilder.aws/
azure | Microsoft Azure | مايكروسوفت أزور | azure | cloud | cloudprovider | | 25 | https://learn.microsoft.com/en-us/training/azure/
gcp | Google Cloud | جوجل كلاود | google cloud platform, gcp | cloud | cloudprovider | | 25 | https://cloud.google.com/docs
scraping | Web Scraping | جمع بيانات الويب | scrapy, beautifulsoup, web-scraping, web scraper | python | | python | 8 | https://docs.scrapy.org/en/latest/intro/tutorial.html
html | HTML and CSS | HTML وCSS | html, css, html5, css3 | | | | 15 | https://developer.mozilla.org/en-US/docs/Learn_web_development
typescript | TypeScript | تايب سكريبت | | javascript | | javascript | 15 | https://www.typescriptlang.org/docs/
csharp | C# | سي شارب | c sharp, csharp | programming | language | | 60 | https://learn.microsoft.com/en-us/dotnet/csharp/
kotlin | Kotlin | كوتلن | | programming | language | | 40 | https://kotlinlang.org/docs/getting-started.html
frontend | Frontend Development | تطوير واجهات المواقع | front-end, front end, frontend, web development, responsive design, responsive layout | programming | | html, javascript | 30 | https://developer.mozilla.org/en-US/docs/Learn_web_development
react | React | رياكت | reactjs, react.js | javascript, frontend | jsframework | javascript | 30 | https://react.dev/learn
vue | Vue.js | فيو جي إس | vue, vuejs, nuxt, nuxt.js | javascript, frontend | jsframework | javascript | 25 | https://vuejs.org/guide/introduction.html
angular | Angular | أنجولار | angularjs, angular.js, rxjs | javascript, frontend | jsframework | typescript | 30 | https://angular.dev/tutorials
redux | Redux | ريدوكس | mobx, redux toolkit, vuex | javascript, frontend | | react | 8 | https://redux.js.org/tutorials/essentials/part-1-overview-concepts
nextjs | Next.js | نكست جي إس | nextjs, next js | react | | react | 12 | https://nextjs.org/learn
reactnative | React Native | رياكت نيتف | react-native | react | | react | 25 | https://reactnative.dev/docs/getting-started
nodejs | Node.js | نود جي إس | nodejs, node js, express.js, expressjs, nestjs, nest.js | javascript, backend | | javascript | 25 | https://nodejs.org/en/learn/getting-started/introduction-to-nodejs
webpack | Webpack | ويب باك | vite, babel, gulp | frontend | | javascript | 6 | https://webpack.js.org/guides/getting-started/
sass | Sass | ساس | scss, tailwind, bootstrap, styled components | html, frontend | | html | 6 | https://sass-lang.com/guide/
jest | Jest | مكتبة Jest | jasmine, react testing library | testing, javascript | | javascript, testing | 6 | https://jestjs.io/docs/getting-started
spring | Spring | سبرينج | spring boot, spring framework, spring mvc, spring cloud, springboot | java, backend, webframework | | java | 35 | https://spring.io/guides
hibernate | Hibernate | هايبرنيت | jpa, spring data | java, orm | | java, sql | 12 | https://hibernate.org/orm/documentation/getting-started/
maven | Maven | مافن | gradle | java | | java | 5 | https://maven.apache.org/guides/getting-started/
junit | JUnit | جي يونت | mockito, testng | testing, java | | java, testing | 6 | https://docs.junit.org/
multithreading | Multithreading | تعدد الخيوط | concurrency, multi-threading, java concurrency | programming | | programming | 12 | https://dev.java/learn/
soap | SOAP | خدمات SOAP | soap api | backend | apistyle | backend | 5 | https://developer.mozilla.org/en-US/docs/Glossary/SOAP
iac | Infrastructure as Code | البنية التحتية ككود | iac, cloudformation | | | cloud | 10 | https://developer.hashicorp.com/terraform/tutorials
terraform | Terraform | تيرافورم | terragrunt | iac | | cloud, linux | 15 | https://developer.hashicorp.com/terraform/tutorials
config_mgmt | Configuration Management | إدارة الإعدادات | configuration management tools | | | linux | 8 |
ansible | Ansible | أنسيبل | Puppet, Chef, saltstack | config_mgmt | | linux | 12 | https://docs.ansible.com/ansible/latest/getting_started/
monitoring | Monitoring and Logging | مراقبة الأنظمة | monitoring tools, monitoring systems, observability, alerting, datadog, zabbix, cloudwatch, monitoring and alerting | | | linux | 10 | https://prometheus.io/docs/introduction/overview/
prometheus | Prometheus and Grafana | بروميثيوس وجرافانا | prometheus, grafana | monitoring | | linux | 10 | https://prometheus.io/docs/introduction/overview/
networks | Computer Networks | شبكات الحاسب | tcp/ip, dns, vpn, vpc, network protocols, load balancing, load balancer | | | | 20 | https://www.khanacademy.org/computing/computers-and-internet
nginx | Nginx | إنجن إكس | apache http server, haproxy | | | linux | 6 | https://nginx.org/en/docs/beginners_guide.html
powershell | PowerShell | باور شيل | | programming | | | 12 | https://learn.microsoft.com/en-us/powershell/
sysadmin | System Administration | إدارة الأنظمة | linux administration, server administration, systems administration, windows server | | | linux | 25 |
serverless | Serverless | الحوسبة بدون خوادم | aws lambda, azure functions, cloud functions | cloud | | cloud | 8 | https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html
data_modeling | Data Modeling | نمذجة البيانات | data modelling, data models, data model, database design, dimensional modeling | databases | | sql | 12 |
streaming | Stream Processing | معالجة البيانات اللحظية | data streaming, kinesis, apache flink, flink, spark streaming, kafka streams, real-time data | bigdata | | python | 15 | https://nightlies.apache.org/flink/flink-docs-stable/
dbt | dbt | أداة dbt | data build tool | etl | | sql | 8 | https://docs.getdbt.com/docs/introduction
cassandra | Cassandra | كاساندرا | dynamodb, hbase | nosql, databases | nosqldb | databases | 10 | https://cassandra.apache.org/doc/latest/
business_analysis | Business Analysis | تحليل الأعمال | business process analysis, business processes, gap analysis | | | | 25 |
requirements | Requirements Analysis | تحليل المتطلبات | requirements gathering, requirement gathering, requirements elicitation, elicitation, requirements management, requirement analysis, business requirements, functional requirements, non-functional requirements, gathering requirements | business_analysis | | | 20 |
user_stories | User Stories and Use Cases | قصص المستخدم وحالات الاستخدام | user stories, user story, use cases, acceptance criteria, product backlog, backlog | requirements | | requirements | 6 | https://www.atlassian.com/agile/project-management/user-stories
bpmn | BPMN | نمذجة العمليات BPMN | business process modeling, business process modelling, process modeling, process mapping | business_analysis | diagram | | 8 | https://camunda.com/bpmn/
uml | UML | لغة UML | sequence diagrams, sequence diagram, class diagrams, activity diagrams | | diagram | | 8 | https://www.uml.org/what-is-uml.htm
prototyping | Prototyping | النماذج الأولية | wireframes, wireframing, wireframe, mockups, mock-ups, balsamiq | | | | 10 | https://help.figma.com/
documentation | Technical Documentation | التوثيق الفني | confluence, project documentation, software requirements specification, srs, functional specifications, functional specification, technical specifications, software documentation | | | | 8 |
stakeholders | Stakeholder Management | إدارة أصحاب المصلحة | stakeholder communication, stakeholders, stakeholder engagement | | | | 8 |
sdlc | SDLC | دورة حياة البرمجيات | software development life cycle, software development lifecycle | | | | 6 |
manual_testing | Manual Testing | الاختبار اليدوي | functional testing, regression testing, smoke testing, exploratory testing, black box testing, acceptance testing, usability testing | testing | | test_design | 15 |
test_design | Test Design and Documentation | تصميم وتوثيق الاختبارات | test cases, test case, test plans, test plan, test documentation, test design, test scenarios, checklists, test design techniques | testing | | | 12 |
bug_tracking | Bug Tracking | تتبع الأخطاء | bug reports, bug reporting, bug report, defect tracking, bug tracking systems, testrail | testing | | | 4 |
test_automation | Test Automation | أتمتة الاختبارات | automated testing, automated tests, automation testing, automated test, autotests | testing | | programming, test_design | 20 |
selenium | Selenium | سيلينيوم | selenium webdriver, webdriver | test_automation | uitest | test_automation | 15 | https://www.selenium.dev/documentation/
cypress | Cypress | سايبرس | | test_automation, javascript | uitest | test_automation, javascript | 12 | https://docs.cypress.io/
playwright | Playwright | بلاي رايت | puppeteer | test_automation | uitest | test_automation | 12 | https://playwright.dev/docs/intro
api_testing | API Testing | اختبار الـ API | postman, soapui, swagger, rest assured | testing | | rest | 8 | https://learning.postman.com/
mobile_testing | Mobile Testing | اختبار تطبيقات الموبايل | mobile application testing, mobile app testing, appium | testing | | test_design | 10 | https://appium.io/docs/en/latest/
performance_testing | Performance Testing | اختبار الأداء | load testing, stress testing, jmeter, gatling | testing | | testing | 12 | https://jmeter.apache.org/usermanual/
pytest | pytest | مكتبة pytest | unittest | testing, python | | python, testing | 6 | https://docs.pytest.org/en/stable/getting-started.html
dotnet | .NET | دوت نت | dotnet, .net core, asp.net, asp.net core, asp.net mvc, .net framework, entity framework, ef core | csharp, backend, webframework | | csharp | 35 | https://learn.microsoft.com/en-us/dotnet/
php | PHP | لغة PHP | php7, php8 | programming | language | | 40 | https://www.php.net/manual/en/tutorial.php
laravel | Laravel | لارافيل | symfony, yii, yii2, codeigniter, zend | php, backend, webframework | | php | 25 | https://laravel.com/docs
wordpress | WordPress | ووردبريس | woocommerce, elementor, magento, drupal, shopify | | cms | | 12 | https://learn.wordpress.org/
ruby | Ruby | لغة Ruby | | programming | language | | 40 | https://www.ruby-lang.org/en/documentation/
rails | Ruby on Rails | روبي أون ريلز | rails, ror | ruby, backend, webframework | | ruby | 30 | https://guides.rubyonrails.org/
rust | Rust | لغة Rust | | programming | language | | 60 | https://doc.rust-lang.org/book/
swift | Swift | سويفت | swiftui, uikit, objective-c, cocoa touch | programming | | | 40 | https://docs.swift.org/swift-book/
ios_dev | iOS Development | تطوير تطبيقات iOS | ios sdk, xcode, core data, coredata, cocoapods, ios app development | mobile | mobileplatform | swift | 35 | https://developer.apple.com/tutorials/swiftui
android_dev | Android Development | تطوير تطبيقات أندرويد | android sdk, android studio, jetpack, jetpack compose, jetpack libraries, retrofit, android app development | mobile | mobileplatform | kotlin | 35 | https://developer.android.com/courses
mobile | Mobile Development | تطوير تطبيقات الموبايل | mobile apps, mobile applications, mobile app development, mobile application development | programming | | programming | 30 |
flutter | Flutter | فلاتر | dart, riverpod | mobile | crossplatform | programming | 30 | https://docs.flutter.dev/get-started/codelab
firebase | Firebase | فايربيز | firestore | cloud | | | 8 | https://firebase.google.com/docs
state_arch | App Architecture Patterns | أنماط بناء التطبيقات | mvvm, mvp, viper, clean architecture, mvc | oop | | oop | 10 |
embedded | Embedded Systems | الأنظمة المدمجة | firmware, microcontrollers, microcontroller, stm32, rtos, freertos, arduino, embedded software, embedded linux | programming | | cpp | 40 | https://docs.arduino.cc/learn/
qt | Qt | مكتبة Qt | qml | cpp | | cpp | 20 | https://doc.qt.io/
game_dev | Game Development | تطوير الألعاب | game design, gameplay, game engines, game engine | programming | | programming | 30 | https://learn.unity.com/
unity | Unity | يونيتي | unity3d, unity 3d | game_dev | gameengine | csharp | 40 | https://learn.unity.com/
unreal | Unreal Engine | أنريل إنجن | ue4, ue5 | game_dev | gameengine | cpp | 45 | https://dev.epicgames.com/documentation/en-us/unreal-engine
blockchain | Blockchain | البلوك تشين | web3, web3.js, ethers.js, ethereum, defi, smart contracts, smart contract | | | programming | 25 | https://ethereum.org/en/developers/docs/
solidity | Solidity | سوليديتي | hardhat, truffle | blockchain, programming | | blockchain | 25 | https://docs.soliditylang.org/
cybersecurity | Cybersecurity | الأمن السيبراني | cyber security, information security, infosec, network security, application security, cloud security, iso 27001 | | | networks | 40 | https://owasp.org/www-project-top-ten/
pentest | Penetration Testing | اختبار الاختراق | pentest, pentesting, burp suite, kali linux, metasploit, vulnerability assessment, vulnerability scanning, owasp, ethical hacking | cybersecurity | | cybersecurity, linux | 40 | https://portswigger.net/web-security
siem | Security Monitoring | مراقبة الأمن | siem, splunk, incident response, soc, threat intelligence, threat modeling, ids/ips | cybersecurity | | cybersecurity | 25 |
windows_admin | Windows and Active Directory | إدارة ويندوز | active directory, windows administration, group policy, office 365, microsoft 365, exchange server | sysadmin | | | 15 | https://learn.microsoft.com/en-us/training/
virtualization | Virtualization | الأنظمة الافتراضية | vmware, hyper-v, proxmox, vsphere, esxi | sysadmin | | linux | 12 |
cisco | Network Equipment | أجهزة الشبكات | cisco, ccna, mikrotik, routers, switches, firewalls, firewall, routing | networks | | networks | 25 | https://www.netacad.com/
tech_support | Technical Support | الدعم الفني | troubleshooting, customer support, help desk, helpdesk, user support, zendesk, freshdesk, ticketing system, intercom | | | | 12 |
db_admin | Database Performance | أداء قواعد البيانات | query optimization, query tuning, performance tuning, stored procedures, database administration, indexes, ssis, ssrs | databases | | sql | 15 | https://use-the-index-luke.com/
project_mgmt | Project Management | إدارة المشروعات | project planning, project manager, pmp, pmbok, prince2, ms project, project delivery | | | | 25 | https://www.pmi.org/learning/library
risk_mgmt | Risk Management | إدارة المخاطر | risk assessment, project risks | project_mgmt | | project_mgmt | 8 |
budgeting | Budgeting | إعداد الميزانيات | budget management, project budget, budgets, cost management | | | | 8 |
estimation | Estimation and Scheduling | التقدير والجدولة | estimations, project estimation, gantt, project schedule, resource planning, sprint planning | project_mgmt | | | 6 |
team_lead | Team Leadership | قيادة الفرق | team management, people management, leadership, mentoring, team lead | | | | 15 |
product_mgmt | Product Management | إدارة المنتجات | product roadmap, roadmap, product strategy, product vision, product development, go-to-market | | | | 25 | https://www.atlassian.com/agile/product-management
user_research | User Research | أبحاث المستخدمين | ux research, usability tests, user interviews, customer interviews, customer development, customer research, user testing | | | | 12 | https://www.nngroup.com/articles/
market_research | Market Research | أبحاث السوق | market analysis, competitor analysis, competitive analysis, competitors analysis | | | | 10 |
ux | UX Design | تصميم تجربة المستخدم | user experience, ux, ux/ui, ui/ux, user flows, user flow, information architecture, interaction design | | | | 30 | https://www.interaction-design.org/literature
ui_design | UI Design | تصميم الواجهات | user interface design, ui, visual design, web design, design systems, design system, typography, app design | | | | 25 | https://m3.material.io/
figma | Figma | فيجما | sketch app, adobe xd, invision, zeplin | prototyping, ui_design | | | 10 | https://help.figma.com/
photoshop | Adobe Photoshop and Illustrator | فوتوشوب وإليستريتور | photoshop, illustrator, adobe illustrator, indesign, adobe creative suite, adobe creative cloud, coreldraw | graphic_design | | | 25 | https://helpx.adobe.com/photoshop/tutorials.html
graphic_design | Graphic Design | التصميم الجرافيكي | graphic designer, brand identity, branding, logo design, banners, illustrations, illustration | | | | 25 |
motion | Motion Design | الموشن جرافيك | after effects, adobe after effects, motion graphics, premiere pro, video editing, animation, cinema 4d | graphic_design | | | 30 | https://helpx.adobe.com/after-effects/tutorials.html
digital_marketing | Digital Marketing | التسويق الرقمي | online marketing, marketing strategy, marketing campaigns, marketing campaign, performance marketing, internet marketing, marketing strategies | | | | 25 | https://skillshop.withgoogle.com/
paid_ads | Paid Advertising | الإعلانات المدفوعة | google ads, facebook ads, meta ads, ppc, google adwords, media buying, tiktok ads, paid campaigns, paid media, ad campaigns, targeted advertising | digital_marketing | | digital_marketing | 15 | https://skillshop.withgoogle.com/
smm | Social Media Marketing | التسويق على السوشيال ميديا | smm, social media, social networks, social media management | digital_marketing | | | 12 |
seo | SEO | تحسين محركات البحث | search engine optimization, link building, keyword research, ahrefs, semrush, serpstat, google search console, on-page | digital_marketing | | | 20 | https://developers.google.com/search/docs/fundamentals/seo-starter-guide
email_marketing | Email Marketing | التسويق بالإيميل | mailchimp, email campaigns, klaviyo, sendgrid, hubspot | digital_marketing | | | 8 |
content_marketing | Content Creation | صناعة المحتوى | content marketing, content strategy, content plan, content creation, content management, content writing | | | | 15 |
writing | Writing and Editing | الكتابة والتحرير | copywriting, writing skills, technical writing, blog posts, articles, proofreading, editing, storytelling | | | | 20 | https://developers.google.com/tech-writing
hr_ops | HR Operations | عمليات الموارد البشرية | hr administration, hr processes, personnel administration, hr management, labor law, labour law, payroll, hr policies, employee relations, hr administrator | | | | 20 |
recruiting | Recruiting | التوظيف | recruitment, talent acquisition, sourcing, interviewing candidates, candidate search, linkedin recruiter, screening, boolean search, headhunting | | | | 15 |
people_dev | Employee Development | تطوير الموظفين | onboarding, performance review, performance reviews, performance management, employee engagement, employer branding, team building, corporate culture, adaptation of | hr_ops | | | 12 |
sales | Sales | المبيعات | b2b sales, sales process, sales strategy, closing deals, upsell, upselling, cross-selling, presales, pre-sales, sales manager, sales funnel | | | | 20 |
lead_gen | Lead Generation | جذب العملاء المحتملين | leads generation, lead gen, cold calls, cold calling, cold emails, linkedin sales navigator, sales navigator, upwork, prospecting, potential clients, new leads | sales | | | 10 |
negotiation | Negotiation | التفاوض | negotiations, negotiating | | | | 8 |
crm | CRM | إدارة علاقات العملاء | crm system, crm systems, salesforce, pipedrive, zoho, customer relationship management | | | | 8 |
client_mgmt | Client Management | إدارة العملاء | account management, customer success, client relations, client relationships, customer relationships, customer service, client communication | | | | 10 |
finance | Financial Analysis | التحليل المالي | financial analytics, financial modeling, financial models, financial reporting, financial reports, financial planning, budget control, forecasting and budgeting, p&l, cash flow | | | excel | 25 | https://www.khanacademy.org/economics-finance-domain/core-finance
accounting | Accounting | المحاسبة | ifrs, gaap, us gaap, bookkeeping, management accounting, quickbooks, taxation | | | | 30 |
agile | Agile | منهجية أجايل | scrum, kanban, jira | | | | 6 | https://scrumguides.org/
"""
SOFT = """
communication | Communication | التواصل | communication skills, presentation skills
teamwork | Teamwork | العمل الجماعي | team player, team work, collaboration
problem_solving | Problem Solving | حل المشكلات | problem-solving, analytical thinking, analytical skills
"""


def parse():
    skills = {}
    for line in SKILLS.strip().splitlines():
        id_, en, ar, aliases, parents, group, first, hours, link = (p.strip() for p in line.split("|"))
        items = lambda text: [x.strip() for x in text.split(",") if x.strip()]
        skills[id_] = {"en": en, "ar": ar, "aliases": items(aliases), "parents": items(parents), "group": group,
                       "first": items(first), "hours": int(hours), "link": link, "soft": False}
    for line in SOFT.strip().splitlines():
        id_, en, ar, aliases = (p.strip() for p in line.split("|"))
        skills[id_] = {"en": en, "ar": ar, "aliases": [a.strip() for a in aliases.split(",")], "parents": [], "group": "",
                       "first": [], "hours": 0, "link": "", "soft": True}
    for id_, s in skills.items():
        for ref in s["parents"] + s["first"]:
            assert ref in skills, f"{id_}: unknown skill {ref}"
    return skills


def esco(item):
    """Return the ESCO address of a skill whose label is the same, else an empty string."""
    id_, skill = item
    query = urllib.parse.urlencode({"text": skill["en"], "type": "skill", "language": "en", "limit": 10})
    try:
        with urllib.request.urlopen("https://ec.europa.eu/esco/api/search?" + query, timeout=30) as r:
            results = json.load(r)["_embedded"]["results"]
    except (OSError, ValueError, KeyError):
        return id_, None
    clean = lambda t: re.sub(r"\s*\(.*?\)|[^\w+#/ ]", "", t).lower().strip()
    names = {clean(skill["en"])} | {clean(a) for a in skill["aliases"]}
    for r in results:
        labels = {clean(r.get("title", ""))} | {clean(r.get("preferredLabel", {}).get("en", ""))}
        if names & labels:
            return id_, r["uri"]
    return id_, ""


if __name__ == "__main__":
    skills = parse()
    with ThreadPoolExecutor(8) as pool:
        found = dict(pool.map(esco, skills.items()))
    for id_, uri in found.items():
        skills[id_]["esco"] = uri or ""
    (DATA / "taxonomy.json").write_text(json.dumps(skills, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(skills), "skills,", sum(bool(u) for u in found.values()), "linked to ESCO,",
          sum(u is None for u in found.values()), "lookups failed")
