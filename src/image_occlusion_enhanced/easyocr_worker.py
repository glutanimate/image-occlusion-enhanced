import sys
import json
import os

def main():
    if len(sys.argv) < 2:
        print("EASYOCR_ERROR:No image path provided")
        sys.exit(1)
        
    img_path = sys.argv[1]
    
    try:
        import easyocr
        import warnings
        warnings.filterwarnings("ignore")
        
        # Initialize reader for Portuguese and English
        # gpu=True is default and will use CUDA if available
        reader = easyocr.Reader(['en', 'pt'])
        
        # Read text from the image
        results = reader.readtext(img_path)
        
        regions = []
        for (bbox, text, prob) in results:
            # bbox is a list of 4 points: [top_left, top_right, bottom_right, bottom_left]
            # each point is [x, y]
            top_left = bbox[0]
            bottom_right = bbox[2]
            
            left = float(top_left[0])
            top = float(top_left[1])
            width = float(bottom_right[0] - top_left[0])
            height = float(bottom_right[1] - top_left[1])
            
            regions.append({
                "left": left,
                "top": top,
                "width": width,
                "height": height
            })
            
        print(f"EASYOCR_RESULT:{json.dumps(regions)}")
        
    except Exception as e:
        import traceback
        traceback.print_exc(file=sys.stderr)
        print(f"EASYOCR_ERROR:{str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
