# DWH-пайплайн и аналитика рынка IT-вакансий (PostgreSQL + Apache Airflow + Streamlit)

🌐 **Язык:** [English](README.md) | **Русский**

---

### О проекте (Executive Summary)
Сквозной проект по Data Engineering и аналитике данных на выборке из **25 114 IT-вакансий** и **160 632 упоминаний навыков** (2017–2021 гг.). Исследование оценивает востребованность технологий, «зарплатную премию» за конкретные навыки (`PERCENTILE_CONT`), долю удалённой работы и конкуренцию среди кандидатов. Реализовано **трёхслойное хранилище данных (`raw` → `dds` → `dm`)** в **PostgreSQL 16**, нелинейная оркестрация с параллельным расчётом витрин, Data Quality проверками и автоматическим экспортом снепшотов в **Apache Airflow**, а также интерактивное веб-приложение в **Streamlit Community Cloud**.

* **Интерактивный дашборд:** [Открыть приложение в Streamlit](https://it-market-dwh-airflow.streamlit.app/)
* **Объём данных:** **25 114** уникальных вакансий | **160 632** нормализованные связи «вакансия — навык» (`1:N`)

---

### Ключевые аналитические выводы
1. **Структура спроса на рынке:** На топ-4 специальности — **Software Engineer** (`8 112` вакансий; `32,3%` рынка), **Data Engineer** (`3 462` вакансии; `13,8%`), **Business Analyst** (`2 009`) и **Data Scientist** (`1 999`) — приходится более **62% всего спроса** в выборке.
2. **Базовые требования против «премиального» стека (на примере Data Engineer):**
   * Базовые навыки — **AWS** (встречается в `68,5%` вакансий), **Python** (`52,7%`) и **SQL** (`52,5%`) — являются обязательным стандартом для роли (**`$126 500`** медианная зарплата), но не дают значимой надбавки к медианной зарплате (`от -4,4% до +4,0%`).
   * Максимальную зарплатную премию относительно медианы специальности (**`$126,5k`**) приносят навыки промышленной разработки и ML-инженерии: **CI/CD** (`+28,3%`), **DataOps** (`+22,1%`), **Kotlin** (`+21,0%`), а также **ML-фреймворки (`scikit-learn` / `Keras`)** (`+31,2%`).
3. **Взрывной рост найма после 2019 года:** Объём публикаций вакансий вырос в **2,7 раза** — с `3 001` в 2017 году и `3 877` в 2019 году до **`6 305` в 2020 году** (`+62,6% YoY`) и **`8 174` в 2021 году** (`+29,6% YoY`).

---

### Архитектура и граф пайплайна (Fan-Out / Fan-In)

```text
[Сырой CSV: 25 114 вакансий]
        │
        ▼  (Task 1: load_raw_layer)
[PostgreSQL: raw.job_postings_raw]
        │
        ▼  (Task 2: load_dds_layer — Python ETL)
[PostgreSQL: dds.vacancies & dds.vacancy_skills]
        │
        ▼  (Task 3: check_dds_quality — Pre-Mart DQ Gate)
        ├──────────────────────────┬──────────────────────────┐
        ▼                          ▼                          ▼
[build_dm_role_overview]   [build_dm_skill_premium]   [build_dm_yearly_trends]
        │                          │                          │
        └──────────────────────────┼──────────────────────────┘
                                   ▼  (Task 7: validate_dm_layer — Post-Mart DQ)
                       [export_marts_snapshot] (Task 8)
                                   │
                                   ▼
                [Интерактивный дашборд: Streamlit + Plotly]
          (Прямое подключение к PostgreSQL + CSV-резерв для облака)
```
### Визуализация пайплайна и дашборда

#### Оркестрация в Apache Airflow (8-задачный Fan-Out / Fan-In DAG)
![Граф Apache Airflow](images/airflow_dag_success.png)

#### Интерактивный дашборд в Streamlit Community Cloud

| Верхний блок: KPI роли и зарплата по навыкам | Нижний блок: Годовая динамика и доля удалёнки |
| :---: | :---: |
| ![Streamlit KPI и навыки](images/streamlit_dashboard_top.png) | ![Streamlit динамика по годам](images/streamlit_dashboard_bottom.png) |

---

### Ключевые инженерные и аналитические решения
1. **Трёхслойная архитектура DWH (`PostgreSQL 16`):**
   * **Слой `raw`:** Бережная загрузка сырого CSV без риска падения на грязных типах данных (`sql/01_raw_layer.sql`).
   * **Слой `dds` (Detailed Data Store):** Дедупликация вакансий (`PK`), нормализованная таблица навыков `1:N` (`dds.vacancy_skills`), приведение почасовых и месячных ставок к единой годовой зарплате и выделение формата работы (`Remote` / `Hybrid` / `Onsite`) (`etl/load_dds.py`).
   * **Слой `dm` (Data Marts):** Параллельный расчёт витрин с использованием **CTE**, **оконных функций** (`RANK() OVER`, `LAG() OVER`, `SUM() OVER`) и расчётом точной медианы и 75-го перцентиля (`PERCENTILE_CONT`) (`sql/03a_dm_role_overview.sql`, `sql/03b_dm_skill_premium.sql`, `sql/03c_dm_yearly_trends.sql`).
2. **Двухэтапный контроль качества данных (Data Quality Gates):**
   * **Pre-Mart Gate (`sql/02b_dq_dds_checks.sql`):** Блокирует обновление витрин при обнаружении дублей, отрицательного числа откликов или некорректных зарплатных вилок в `dds`. На этапе аудита тест выявил **143 вакансии с перепутанными границами вилки (`min_pay > max_pay`)**, что было автоматически исправлено в ETL-скрипте `etl/load_dds.py`.
   * **Post-Mart Validation (`sql/04_dq_dm_checks.sql`):** Проверяет заполненность всех трёх витрин перед запуском экспорта `export_marts_snapshot` (`etl/export_marts.py`).
3. **Автоматизированный стек Docker + Apache Airflow (`docker-compose.yaml`):**
   * Использует `LocalExecutor` на базе PostgreSQL для настоящего параллельного выполнения 3 задач построения витрин, а также автоматически создаёт пользователя `admin` и подключение `it_market_postgres` при старте контейнера.
4. **Гибридный BI-продукт (`Streamlit` + `Plotly`):**
   * При наличии `.env` читает витрины напрямую из живой БД **PostgreSQL (`dm.*`)**, а при развёртывании в облаке Streamlit Community Cloud автоматически переключается на предрассчитанные CSV-снепшоты из `marts_data/` (`app.py`).

---

### Структура репозитория
```text
it-market-dwh-airflow/
├── docker-compose.yaml            # PostgreSQL 16 + Airflow 2.10 (LocalExecutor + auto-conn)
├── .env.example                   # Шаблон переменных окружения
├── dags/
│   └── it_market_dwh_dag.py       # Нелинейный DAG (8 задач) с Pre/Post DQ и экспортом
├── datasets/
│   └── job_postings.csv           # Исходный датасет (25 114 IT-вакансий)
├── etl/
│   ├── load_dds.py                # Python ETL: парсинг навыков, нормализация зарплат и DQ-фиксы
│   └── export_marts.py            # Экспорт витрин dm.* для облачного резерва
├── sql/
│   ├── 01_raw_layer.sql           # Схемы DWH (raw, dds, dm) и загрузка сырого CSV
│   ├── 02b_dq_dds_checks.sql      # Pre-mart тесты качества данных
│   ├── 03a_dm_role_overview.sql   # Витрина: роли, грейды и форматы работы
│   ├── 03b_dm_skill_premium.sql   # Витрина: спрос и зарплатная премия за навыки (%)
│   ├── 03c_dm_yearly_trends.sql   # Витрина: годовая динамика спроса и удалёнки (LAG)
│   └── 04_dq_dm_checks.sql        # Post-mart валидация витрин
├── images/                        # Airflow DAG & Streamlit скриншоты
├── marts_data/                    # Предрассчитанные витрины для облачного деплоя
├── app.py                         # Интерактивный дашборд на Streamlit + Plotly
├── requirements.txt               # Зависимости приложения
├── README.md                      # Документация на английском
└── README_RU.md                   # Документация на русском
```

---

### Как запустить локально
1. **Создайте файл окружения:**
   ```bash
   cp .env.example .env
   ```
2. **Поднимите PostgreSQL и Apache Airflow через Docker Compose:**
   ```bash
   docker compose up -d
   ```
3. **Запустите пайплайн в интерфейсе Airflow:**
   * Откройте `http://localhost:8080` (логин: `admin` / `admin` — подключение `it_market_postgres` настраивается автоматически) и запустите DAG **`it_market_dwh_pipeline`**.
4. **Запустите Streamlit-дашборд локально:**
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
