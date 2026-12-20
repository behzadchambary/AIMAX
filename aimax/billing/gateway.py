class PaymentGatewayNotConfigured(RuntimeError): pass
class PaymentGateway:
    def create_payment(self,*args,**kwargs): raise PaymentGatewayNotConfigured("Gateway not configured.")
    def verify_payment(self,*args,**kwargs): raise PaymentGatewayNotConfigured("Gateway not configured.")
