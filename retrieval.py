from pypdf import PdfReader

PDF_PATH = "data/Règlement d'étude bachelor.pdf"  

def extract_text(path: str) -> str:
    """reads the pdf and return it in one string"""
    
    reader = PdfReader(path) 
    pages_text = []
    
    for page in reader.pages : 
        pages_text.append(page.extract_text())
    final_text = "\n".join(pages_text)
    return final_text


if __name__ == "__main__":
    text = extract_text(PDF_PATH)
    print (f"Number of chars : {len(text)}")
    print (text[0:3000])




