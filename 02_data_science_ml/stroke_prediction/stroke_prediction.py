from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.impute import KNNImputer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

# =========================================================
# STEP 1: UNDERSTAND THE DATASET
# =========================================================
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / 'outputs'
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(BASE_DIR / 'data' / 'stroke_dataset.csv')
print("Shape:", df.shape)
print("Missing values:\n", df.isnull().sum())
print("Target distribution:\n", df['stroke'].value_counts())

# # ---- Outlier check (boxplots, IQR count) ----
# fig, axes = plt.subplots(1, 3, figsize=(15,5))
# for ax, col in zip(axes, ['age','avg_glucose_level','bmi']):
#     ax.boxplot(df[col].dropna())
#     ax.set_title(f'{col} - Outlier Check')
#     Q1, Q3 = df[col].quantile(0.25), df[col].quantile(0.75)
#     IQR = Q3 - Q1
#     lower, upper = Q1 - 1.5*IQR, Q3 + 1.5*IQR
#     n_out = ((df[col] < lower) | (df[col] > upper)).sum()
#     ax.set_xlabel(f'Outliers: {n_out}')
#     print(f"{col}: {n_out} outliers (bounds: {lower:.1f} to {upper:.1f})")
# plt.tight_layout()
# plt.savefig(OUTPUT_DIR / 'outlier_check.png', dpi=100)
# # plt.show()

# =========================================================
# STEP 2: CLEAN THE DATA (no rows/columns dropped)
# =========================================================
mode_ht = df['hypertension'].mode()[0]
df['hypertension'] = df['hypertension'].fillna(mode_ht).astype(int)

df.loc[df['bmi'] == 0, 'bmi'] = np.nan
df.loc[df['avg_glucose_level'] == 0, 'avg_glucose_level'] = np.nan

for col in ['avg_glucose_level', 'bmi']:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    lower = max(Q1 - 1.5 * IQR, 0)
    upper = Q3 + 1.5 * IQR
    df[col] = df[col].clip(lower, upper)

knn_cols = ['age', 'hypertension', 'heart_disease', 'avg_glucose_level', 'bmi']
knn_imputer = KNNImputer(n_neighbors=5)
df[knn_cols] = knn_imputer.fit_transform(df[knn_cols])

for col in ['gender', 'ever_married', 'work_type', 'Residence_type']:
    df[col] = df[col].fillna(df[col].mode()[0])
df['smoking_status'] = df['smoking_status'].fillna('Unknown')

print("\nFinal shape:", df.shape)
print("Remaining missing values:", df.isnull().sum().sum())
df.to_csv(OUTPUT_DIR / 'stroke_cleaned.csv', index=False)

# =========================================================
# STEP 4: EXPLORE THE DATA (EDA)
# =========================================================

print("\n=== DESCRIPTIVE STATISTICS ===")

for col in ['age', 'avg_glucose_level', 'bmi']:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)

    print(f"\n--- {col} ---")
    print("Mean:", round(df[col].mean(), 2))
    print("Median:", round(df[col].median(), 2))
    print("Mode:", df[col].mode()[0])
    print("Variance:", round(df[col].var(), 2))
    print("Std Dev:", round(df[col].std(), 2))
    print("IQR:", round(Q3 - Q1, 2))
    print("Skewness:", round(df[col].skew(), 3))
    print("Kurtosis:", round(df[col].kurt(), 3))


# =========================================================
# VISUALIZATIONS
# =========================================================

# Three remaining graphs, so use one row and three columns
fig, axes = plt.subplots(1, 3, figsize=(18, 5))


# 1. Univariate: BMI distribution
axes[0].hist(
    df['bmi'],
    bins=20,
    color='salmon',
    edgecolor='black'
)

axes[0].set_title('BMI Distribution (Univariate)')
axes[0].set_xlabel('BMI')
axes[0].set_ylabel('Frequency')


# 2. Bivariate: Age vs Stroke boxplot
df.boxplot(
    column='age',
    by='stroke',
    ax=axes[1]
)

axes[1].set_title('Age vs Stroke (Bivariate)')
axes[1].set_xlabel('Stroke Status')
axes[1].set_ylabel('Age')

# Remove automatic pandas title
plt.suptitle('')


# 3. Multivariate: Correlation heatmap
corr = df[
    [
        'age',
        'hypertension',
        'heart_disease',
        'avg_glucose_level',
        'bmi',
        'stroke'
    ]
].corr()

im = axes[2].imshow(
    corr,
    cmap='coolwarm',
    vmin=-1,
    vmax=1
)

axes[2].set_xticks(range(len(corr.columns)))
axes[2].set_xticklabels(
    corr.columns,
    rotation=45,
    ha='right'
)

axes[2].set_yticks(range(len(corr.columns)))
axes[2].set_yticklabels(corr.columns)

# Display correlation values inside heatmap
for i in range(len(corr)):
    for j in range(len(corr)):
        axes[2].text(
            j,
            i,
            f'{corr.iloc[i, j]:.2f}',
            ha='center',
            va='center',
            fontsize=8
        )

axes[2].set_title('Correlation Heatmap (Multivariate)')

# Add correlation colour scale
fig.colorbar(im, ax=axes[2], fraction=0.046, pad=0.04)


plt.tight_layout()
plt.savefig(
    OUTPUT_DIR / 'eda_plots.png',
    dpi=100,
    bbox_inches='tight'
)

plt.show()

# =========================================================
# STEP 6: PREPARE DATA FOR MODELING (train/test split only)
# =========================================================
X = df.drop(columns=['stroke'])
y = df['stroke']

cat_cols = ['gender','ever_married','work_type','Residence_type','smoking_status']
num_cols = ['age','hypertension','heart_disease','avg_glucose_level','bmi']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
print("\nTrain:", X_train.shape, "Test:", X_test.shape)

encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
encoder.fit(X_train[cat_cols])

def encode(X_part):
    encoded = pd.DataFrame(encoder.transform(X_part[cat_cols]),
                            columns=encoder.get_feature_names_out(cat_cols), index=X_part.index)
    return pd.concat([X_part[num_cols], encoded], axis=1)

X_train_enc = encode(X_train)
X_test_enc = encode(X_test)

scaler = StandardScaler()
X_train_enc[num_cols] = scaler.fit_transform(X_train_enc[num_cols])
X_test_enc[num_cols] = scaler.transform(X_test_enc[num_cols])

# =========================================================
# STEP 7 & 8: TRAIN & EVALUATE MODELS
# =========================================================
models = {
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
    'Decision Tree': DecisionTreeClassifier(random_state=42),
    'Random Forest': RandomForestClassifier(random_state=42)
}

print("\n=== MODEL RESULTS ===")
for name, model in models.items():
    model.fit(X_train_enc, y_train)
    preds = model.predict(X_test_enc)
    cm = confusion_matrix(y_test, preds)
    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds)
    rec = recall_score(y_test, preds)
    f1 = f1_score(y_test, preds)
    print(f"\n{name}\nConfusion Matrix:\n{cm}\nAccuracy: {acc:.3f} | Precision: {prec:.3f} | Recall: {rec:.3f} | F1: {f1:.3f}")

# =========================================================
# PREDICT ON A NEW PERSON - USER ENTERS VALUES
# =========================================================
print("\nEnter the person's details:\n")

gender = input("Gender (Male/Female): ")
age = float(input("Age: "))
hypertension = int(input("Hypertension (0 = No, 1 = Yes): "))
heart_disease = int(input("Heart disease (0 = No, 1 = Yes): "))
ever_married = input("Ever married (Yes/No): ")
work_type = input("Work type (Private/Self-employed/Govt_job/children): ")
Residence_type = input("Residence type (Urban/Rural): ")
avg_glucose_level = float(input("Average glucose level: "))
bmi = float(input("BMI: "))
smoking_status = input("Smoking status (never smoked/formerly smoked/smokes/Unknown): ")

new_person = pd.DataFrame({
    'gender': [gender], 'age': [age], 'hypertension': [hypertension],
    'heart_disease': [heart_disease], 'ever_married': [ever_married],
    'work_type': [work_type], 'Residence_type': [Residence_type],
    'avg_glucose_level': [avg_glucose_level], 'bmi': [bmi],
    'smoking_status': [smoking_status]
})

new_encoded = encode(new_person)
new_encoded[num_cols] = scaler.transform(new_encoded[num_cols])

best_model = models['Logistic Regression']
prediction = best_model.predict(new_encoded)
probability = best_model.predict_proba(new_encoded)

print("\n--- RESULT ---")
print("Predicted stroke:", "Yes" if prediction[0] == 1 else "No")
print(f"Probability \n No stroke: {probability[0][0]:.2f} | Stroke: {probability[0][1]:.2f}")