import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(BASE_DIR / "data" / "students_performance.csv")


# 'parental_education=df.groupby("parental level of education")[['math score', 'reading score', 'writing score']].mean()
# df['math score'] = pd.to_numeric(df['math score'])
# df['reading score'] = pd.to_numeric(df['reading score'])
# df['writing score'] = pd.to_numeric(df['writing score'])
df["Average"] = (
    df["math score"] +
    df["reading score"] +
    df["writing score"]
) / 3



iff=df.groupby("test preparation course")[["Average"]].mean()
print(iff)
iff.plot(kind="bar",figsize=(10, 5))
plt.show()

print('-'*70)

parental_education=df.groupby("parental level of education")[['Average']].mean()
print(parental_education)
parental_education.plot(kind="bar",figsize=(10, 5))
plt.show()

print('-'*70)
gendre=df.groupby("gender")[['Average']].mean()
print(gendre)
gendre.plot(kind="bar",figsize=(10, 5))
plt.show()
print('-'*70)



m=df['math score'].mean()

m1=df['reading score'].mean()

m2=df['writing score'].mean()


print(f"Average of math : {m} \n " 
      f"Average of reading score: {m1} \n "
      f"Average of writing score : {m2} \n ")

averages= df[['math score', 'reading score', 'writing score']].mean()



if m1>m and m1>m2:
    larger=m1
    print(f"higest Score is of reading score : {larger}")
elif m>m1 and m>m2:
    larger=m
    print(f"higest Score is of math score : {larger}")
else:
    larger=m2
    print(f"higest Score is of writing score: {larger}")


averages.plot(kind='box')
plt.show()

print('-'*70)

df[['math score', 'reading score', 'writing score']].plot(kind='box', figsize=(8, 6))

plt.title("Box Plot of Student Scores")
plt.ylabel("Scores")
plt.show()
    
