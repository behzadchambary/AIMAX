class StorageNotConfigured(RuntimeError): pass
class ObjectStorage:
    def save(self,*args,**kwargs): raise StorageNotConfigured("Persistent object storage is not configured.")
    def create_download_url(self,*args,**kwargs): raise StorageNotConfigured("Persistent object storage is not configured.")
