# AI Internship Portfolio

Source code of the projects completed during a six-week AI internship at Nextbridge Ltd.
(2 July to 13 August 2026) by Iffat Batool, FA23-BCS-067, COMSATS University Islamabad, Lahore Campus.

| Folder | Week | Description |
|---|---|---|
| `01_python_foundations/tic_tac_toe` | 1 | Console Tic-Tac-Toe: human versus random computer player |
| `01_python_foundations/binary_search` | 1 | Iterative binary search |
| `01_python_foundations/sudoku_solver` | 1 | Sudoku solver using recursive backtracking |
| `01_python_foundations/subscription_billing` | 1 | Object-oriented subscription billing system with CSV storage |
| `02_data_science_ml/student_performance_eda` | 2 | Exploratory analysis of a student performance dataset |
| `02_data_science_ml/cgpa_regression` | 2 | Linear regression predicting package from CGPA |
| `02_data_science_ml/stroke_prediction` | 2–3 | Data cleaning, EDA and classification of stroke cases |
| `02_data_science_ml/sentiment_analysis` | 3 | Sentiment analysis of Reddit comments: TF-IDF + Logistic Regression baseline and fine-tuned BERT (notebook) |
| `03_rag_chatbots/single_pdf_rag` | 4 | RAG chatbot over one legal PDF (Google Gemini) |
| `03_rag_chatbots/multi_pdf_rag` | 4 | RAG chatbot over several uploaded PDFs (local Ollama models) |
| `04_credtrail_resume_analyzer` | 5–6 | CredTrail: AI resume analysis and job matching (FastAPI, Ollama, Vite) |

Each project is independent. Python 3.12 or later is recommended; create a separate virtual environment per project.

## Running the projects

```bash
# Week 1 (standard library only)
python 01_python_foundations/tic_tac_toe/game.py
python 01_python_foundations/binary_search/binary_search.py
python 01_python_foundations/sudoku_solver/sudoku_solver.py
python 01_python_foundations/subscription_billing/main.py

# Week 2 (pip install pandas numpy matplotlib seaborn scikit-learn)
python 02_data_science_ml/student_performance_eda/eda_student_performance.py
python 02_data_science_ml/cgpa_regression/linear_regression.py
python 02_data_science_ml/stroke_prediction/stroke_prediction.py
```

The Week 3 sentiment analysis is a Jupyter notebook (Google Colab, GPU recommended); the RAG chatbots,
the sentiment analysis and CredTrail have their own instructions in their folders. The sentiment
dataset is third-party data under CC BY-NC-SA 4.0; see its folder README for the source and licence.
Secrets are never committed: copy `.env.example` to `.env` and fill in the values.

## Work timeline

Dates are when the files were last saved while the work was done.

| Project | Worked on |
|---|---|
| `01_python_foundations/tic_tac_toe` | 6 – 24 Jul 2026 |
| `01_python_foundations/binary_search`, `sudoku_solver` | 7 Jul 2026 |
| `01_python_foundations/subscription_billing` | 10 Jul 2026 |
| `02_data_science_ml/student_performance_eda` | from 15 Jul 2026 |
| `02_data_science_ml/cgpa_regression` | from 16 Jul 2026 |
| `02_data_science_ml/stroke_prediction` | 17 – 20 Jul 2026 |
| `02_data_science_ml/sentiment_analysis` | 20 – 24 Jul 2026 (Week 3, per the weekly log; original file dates were not preserved, added to the repository on 2 Dec 2026) |
| `03_rag_chatbots/single_pdf_rag` | 27 – 29 Jul 2026 |
| `03_rag_chatbots/multi_pdf_rag` | 27 – 31 Jul 2026 |
| `04_credtrail_resume_analyzer` | 4 Aug – 11 Sep 2026 (see commit history) |
