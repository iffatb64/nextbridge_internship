from subscription_plan import SubscriptionPlan
class EnterprisePlan(SubscriptionPlan):
    def __init__(self,plan_name,monthly_price,max_mem,account_manager):
        super().__init__(plan_name,monthly_price,max_mem)
        self.account_manager=account_manager
        
    
    def show(self):
        super().show()
        print(f"Account Manager Name:  {self.account_manager}")
        
    def billing_summary(self):
       return f"{self.plan_name} :  {self._monthly_price}  Managed by : {self.account_manager}"
        
    

        