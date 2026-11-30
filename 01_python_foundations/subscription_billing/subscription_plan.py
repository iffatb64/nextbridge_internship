from abc import ABC, abstractmethod
class SubscriptionPlan(ABC):
    
    #class attribute
    currency = "USD"
    
    #constructor for every object called on its own 
    def __init__(self,plan_name,monthly_price,max_mem):
        self.plan_name=plan_name
        self._monthly_price=monthly_price
        self._max_mem=max_mem
    
    #instance method 
    def check_mem(self,mem):
        if mem <= self._max_mem :
            return True
        return False

#Accept only positive values not even 0,
#controlled access to outside the class
#not accpeting string    
    @property       
    def monthly_price(self):
            return self._monthly_price
         
    @monthly_price.setter 
    def monthly_price(self,monthly_price):
        try:
            if monthly_price<=0 :
                print("invalid Values")
            else:
             self._monthly_price=int(monthly_price)     
        except (ValueError, TypeError):
            print("invalid Values")
    
    @property
    def max_mem(self):
            return self._max_mem
            
    @max_mem.setter 
    def max_mem(self, max_mem):
        try:
            if max_mem<=0  :
                print("invalid Values")
            else: 
             self._max_mem=int(max_mem)
        except ValueError:
            print("invalid Values")
    
    
                   
    def show(self):
        print(f"plan_name         : {self.plan_name}")
        print(f"monthly_price     : {self._monthly_price}")
        print(f"max_mem           : {self._max_mem}")
        print(SubscriptionPlan.currency)
    
    @abstractmethod
    def billing_summary(self):
        pass

class StandardPlan(SubscriptionPlan):
    def billing_summary(self):
        return f"{self.plan_name} plan: {self._monthly_price} {SubscriptionPlan.currency}/month"
    
        
# #creating objects            
# b_plan=SubscriptionPlan("basic",100, 10)
# p_plan=SubscriptionPlan("pro", 200, 20)
# E_plan=SubscriptionPlan("Enterprise",300, 30)
    
# b_plan.show()
# p_plan.show()
# E_plan.show()

# print(b_plan.currency, p_plan.currency, E_plan.currency)

# #updating class attribute
# SubscriptionPlan.currency = "EUR"
# print(b_plan.currency, p_plan.currency, E_plan.currency)

# #updating instance attribute
# b_plan.monthly_price = 999
# print(b_plan.monthly_price, p_plan.monthly_price, E_plan.monthly_price)


# # try an invalid value to prove protection works
# b_plan.monthly_price = -50   # should print "invalid Values" and NOT change the price
# print(b_plan.monthly_price)  # still 999, untouched
# # try an invalid value to prove protection works




   
