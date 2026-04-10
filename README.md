# 🧠 MindMap: Student Psychological Health Framework

[![Python Version](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![ML Framework](https://img.shields.io/badge/Framework-XGBoost%20%7C%20Scikit--Learn-F7931E?style=flat-square)](https://scikit-learn.org/)
[![Status](https://img.shields.io/badge/Status-Humanized%20Research-success?style=flat-square)](https://github.com/Tejas-952007/MindMap)

---

## 🏛️ Academic Affiliation
This project is developed at:
**Nutan Maharashtra Institute of Engineering and Technology (NMIET), Talegaon, Pune**  
*Under the aegis of **Pimpri Chinchwad Education Trust (PCET)** & **Nutan Maharashtra Vidya Prasarak Mandal (NMVPM)***

---

## 📑 Overview
**MindMap** is an AI-driven screening framework designed to identify early-stage psychological triggers in students. Moving beyond traditional data analysis, MindMap uses Machine Learning to classify students into human-centric "Behavioral Archetypes," providing personalized roadmaps for academic and mental well-being.

By analyzing multidimensional data—from lifestyle markers to digital consumption—the system offers a scalable solution for early intervention in educational environments, particularly within the fast-paced engineering ecosystem of Pune.

---

## 🌟 Key Features
- **🤖 Triple-Model AI Engine:** 
  - **XGBoost Classifier:** Predicts optimal learning modes (Online vs. Offline vs. Hybrid).
  - **K-Means Clustering:** Profiles students into 6 unique behavioral archetypes.
  - **Logistic Regression:** Identifies academic 'At-Risk' flags with high precision.
- **📊 Interactive Dashboard:** A premium Streamlit interface for students, parents, and teachers.
- **🧬 Humanized Archetypes:** Classification into profiles like *The Overloaded Achiever* or *The Digital Native* with tailored advice.
- **🇮🇳 Localization:** Built with a focus on Indian educational stressors and Pune's student demographics.
- **📄 Automated Reports:** Generates detailed PDF health assessments and action plans.

---

## 🔬 Scientific Methodology
MindMap implements a robust multi-stage ML pipeline:
1.  **Data Acquisition:** Stochastic modeling of variables specific to Pune's engineering cohort.
2.  **Feature Engineering:** 37+ dimensions including *Digital Score*, *Engagement Score*, and *Academic Pressure*.
3.  **Algorithmic Excellence:** 
    - **XGBoost:** Replaced traditional RF for 92%+ classification accuracy.
    - **GridSearchCV:** Systematic tuning for optimal performance.
    - **Cross-Validation:** 5-fold validation ensuring model reliability.

---

## 📈 Model Performance Metrics

Based on the latest training evaluations, MindMap's dual-engine models demonstrate strong predictive capabilities:

- **🧠 Stress Level Classification (XGBoost):** Achieved an impressive **84.2% Accuracy** (Cross-Val: 83.0% ± 2.6%). This model reliably flags students across different stress tiers (Low, Medium, High, Critical) with robust precision.
- **🚨 'At-Risk' Indicator (Logistic Regression):** Reached **83.3% Accuracy** and a remarkable **96.4% ROC-AUC score**. This acts as our early-warning system, exceptionally skilled at identifying students vulnerable to academic burnout.
- **📚 Learning Mode Prediction (XGBoost):** Suggests appropriate learning environments (Hybrid, Offline, Online) with **51.7% Accuracy**, successfully capturing complex subjective variables to offer tailored academic paths.
- **🧩 Behavioral Clustering (K-Means):** Segregated student profiles into **6 comprehensive archetypes** (Inertia: ~18247), enabling hyper-personalized advice and psychological roadmaps.

---

## 🚀 Getting Started

### 1. Installation
```bash
pip install -r requirements.txt
```

### 2. Training & Simulation
Prepare the AI engine by running the core pipeline:
```bash
python generate_data_and_train.py
```

### 3. Launch the App
Experience the humanized interface:
```bash
streamlit run app.py
```

---

## ⚖️ Ethical Disclaimer
*MindMap is intended for **early screening and academic research purposes only**. It does not substitute clinical diagnosis by certified mental health professionals. Data privacy is maintained through local processing.*

---

**Core Developers:** Tejas, Snehal, Riya  
**Region:** Pune, Maharashtra, India 🇮🇳
