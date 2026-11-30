

def binary(arr,target):
    left=0
    right=len(arr)-1

    while left <= right:
    
        mid = (left+right)//2
        
        if arr[mid] == target:
            return mid
        
        
        if arr[mid] >target:
            right= mid-1
        else:
            left= mid+1
    return -1

n= int(input("How many values do you want to enter : "))
arr=[]
for i in range(n):
    value=int(input("Enter values: "))
    arr.append(value)
    
target=int(input("ENter target value: "))

result=binary(arr,target)
    
if result != -1:
    print("TArget found ", result)
else:
    print("not found")          
            
    
    