from subscription_plan import SubscriptionPlan
class TrialPlan(SubscriptionPlan):
    def  __init__(self,plan_name,monthly_price,max_mem,trial_days):
        super().__init__(plan_name,monthly_price,max_mem)
        self._monthly_price=0
        self.trial_days=trial_days
    
    def is_expired(self,days_used):
        if days_used> self.trial_days:
            return True
        return False
    
    def billing_summary(self):
        
        return f"{self.plan_name} :  {self._monthly_price}"
    
    
        
    

# t=TrialPlan("TrialPlan",0,1,15)