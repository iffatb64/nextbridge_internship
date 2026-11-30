import pandas as pd 
import numpy as np 
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


df=  pd.read_csv(BASE_DIR / "data" / "cgpa_package.csv")
print(df.head())

# # just drawing data in the graph 
# plt.scatter(df['cgpa'], df["package"])
# plt.xlabel("CGPA")
# plt.ylabel('Package')
# plt.show()

# applying algo to train a model 
#step 1:
    # separete rows and columns
X= df.iloc[:,0:1]
y= df.iloc[:,-1] 

print(f"X_xaxis :{X}")
print("-"*60)
print(f"y_xaxis :{y}")
print("-"*60)

# step 2
    #data ko 2 set mein divide kr raha hain 
    # jismein ik half sa model ko train krin ga 
    # or dosra half sa test krin ga model ko 

from sklearn.model_selection import train_test_split
X_train,X_test,y_train,y_test=train_test_split(
    X,
    y,
    # 20 percent of data get splitted- for testing 
    test_size=0.2, 
    # This fixes the random split.Without it,
    # every time you run the code,
    # different rows will be selected.with this
    #  Python always chooses the same rows.  
    random_state=2)




#now we are ready to apply algorithm

from sklearn.linear_model import LinearRegression
lr=LinearRegression()
lr.fit(X_train,y_train)

print(f"Xtest  :{X_test}")
print("-"*60)
print(f" Ytest :{y_test}")

prediction=lr.predict(X_test.iloc[[2]])
# print(prediction)


plt.scatter(df['cgpa'], df["package"])
plt.plot(X_train,lr.predict(X_train),color='red')
plt.xlabel("CGPA")
plt.ylabel('Package')
plt.show()

# as we know y=mx+c   now slope==m , intercept= c
        # m= lr.coef_ this is returning the numpy array
m= lr.coef_[0]
print(m)
c=lr.intercept_
print(c)

# y=mx+c
# pre
start=m*9.2 +c
print(f"Start :  {start}")

