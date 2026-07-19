def oneline(text: str):
    return text.replace("\n"," ")

def read_file(path):
    try:
        file = open(path,"r+")
        text = file.read()
        return oneline(text)
    except Exception as e:
        print(f"File reading error occured,{e}")