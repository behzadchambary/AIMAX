def clean_text(value,max_length=5000):
    if not isinstance(value,str): raise ValueError("Text required.")
    value=value.strip()
    if len(value)>max_length: raise ValueError("Text too long.")
    return value
