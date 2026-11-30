from subscription_plan import SubscriptionPlan
class Customer:
    
    def __init__(self, name, email,balance):
        self.name=name
        #protected( checking validity even at creation )
        self.valid_email=email
        #private
        self.__balance=balance
        self._subscribed_plan=None
        self._current_members = 0
        

    @property
    def valid_email(self):
        return self._email
    
    @valid_email.setter    
    def valid_email(self, email):
        if '@' not in email:
            print("Enter valid E-mail")
        else:
            self._email=email

    
    #balnce attribute is updated by two of methods
    @property
    def balance(self):
        return self.__balance
    #method 1      
    def charge(self,amount):
        if amount <= 0 :
            return False
        else:
            self.__balance +=amount
            return True
    #method 2
    def record_payment(self,amount):
        if amount<=0:
            return False        
        if self.__balance >=amount:
                self.__balance -=amount
                return True
        else:
            print("Cannot pay more than it is owed")
            return False
        
    #composition 
    #method checking the varable form the class it is composing    
    def subscribe(self,plan):
        if isinstance(plan, SubscriptionPlan):
            self._subscribed_plan=plan
            print(f"{self.name} subscribed to {plan.plan_name} plan.")
        else:
            print("  Invalid Plan . ")
    
    def monthly_bill(self):
        if  self._subscribed_plan ==None:
            print("No Active plan ")
            return
        price = self._subscribed_plan.monthly_price
        self.charge(price)
        print(f"{self.name} billed {price} {SubscriptionPlan.currency} for {self._subscribed_plan.plan_name} plan.")
        
        
    def add_team_members(self, count):
        if self._subscribed_plan is None:
            print("No active plan — subscribe to a plan first.")
            return

        if self._subscribed_plan.check_mem(count):
            self._current_members = count
            print(f"{count} team members added successfully.")
        else:
            print(f"Cannot add {count} members — exceeds plan limit.")
   
        
        
    
    
            
        
               
       
# c1=Customer('Ali','ali@example.com',0)
# c2=Customer('hamza','hamza@example.com',0)

# c1.charge(100)
# c1.record_payment(80)
# print("c1 balance:", c1.balance)   # should be 20

# c1.record_payment(1000)   # should fail  cannot pay more than owed
# print("c1 balance after failed payment:", c1.balance)   # still 20
            
            
            
        
              
        
        
        