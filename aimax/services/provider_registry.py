class ProviderRegistry:
    def __init__(self): self._items={}
    def register(self,name,provider): self._items[name]=provider
    def get(self,name): return self._items.get(name)
    def available(self): return sorted(self._items)
providers=ProviderRegistry()
