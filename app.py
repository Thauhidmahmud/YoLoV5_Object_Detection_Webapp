# import os 
# from yoloapp.utils.main_utils import encodeImagetoBase64, decodeImage
# from flask import Flask, request, jsonify, render_template, Response 
# from flask_cors import CORS, cross_origin 


# app = Flask(__name__)
# CORS(app)


# class ClientApp:
#     def __init__(self):
#         self.filename = "inputImage.jpg"



# @app.route("/")
# def home():
#     return render_template("index.html")



# @app.route("/predict", methods=["GET", "POST"])
# @cross_origin()
# def predictRoute():
#     try:
#         image = request.json["image"]
#         decodeImage(image, clApp.filename)

#         os.system("cd yolov5/ && python detect.py --weights best.pt --img 416 --conf 0.5 --source ../data/inputImage.jpg")
#         opencodedbase64 = encodeImagetoBase64("yolov5/runs/detect/exp/inputImage.jpg")
#         result = {"image": opencodedbase64.decode('utf-8')}
#         os.system("rm -rf yolov5/runs")
#         return jsonify(result)


#     except Exception as e:
#         return jsonify({"error": str(e)})
    



# @app.route("/live", methods=['GET'])
# @cross_origin()
# def detectLive():
#     try:
#         os.system("cd yolov5/ && python detect.py --weights best.pt --img 416 --conf 0.5 --source 0")
#         os.system("rm -rf yolov5/runs")
#         return "Camera starting!!" 

#     except ValueError as val:
#         print(val)
#         return Response("Value not found inside  json data")

    



# if __name__ == "__main__":
#     clApp = ClientApp()
#     app.run(host="0.0.0.0", port=8080, debug=True)




import os
import sys
import subprocess
import gdown
from pathlib import Path
from yoloapp.utils.main_utils import encodeImagetoBase64, decodeImage
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS, cross_origin

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent
YOLO_DIR = BASE_DIR / "yolov5"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

INPUT_IMAGE = DATA_DIR / "inputImage.jpg"
MODEL_PATH = YOLO_DIR / "best.pt"
OUTPUT_DIR = YOLO_DIR / "runs" / "detect" / "flask_prediction"

GOOGLE_DRIVE_FILE_ID = "13UJv9ENDh3NCoYIc8CqYGfGyECKqnGp_"

def download_model():
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    if MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 0:
        print("YOLOv5 model already exists!")
        return

    print("Downloading YOLOv5 model from Google Drive...")
    url = f"https://drive.google.com/uc?id={GOOGLE_DRIVE_FILE_ID}"

    downloaded_file = gdown.download(url, str(MODEL_PATH), quiet=False)

    if downloaded_file is None or not MODEL_PATH.exists() or MODEL_PATH.stat().st_size == 0:
        raise RuntimeError("Google Drive model download failed!")

    print("Model downloaded successfully!")

class ClientApp:
    def __init__(self):
        self.filename = "inputImage.jpg"

clApp = ClientApp()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/predict", methods=["POST"])
@cross_origin()
def predictRoute():
    try:
        data = request.get_json(silent=True) or {}
        image = data.get("image")

        if not image:
            return jsonify({"error": "No image received!"}), 400

        decodeImage(image, clApp.filename)
        print("Input image exists:", INPUT_IMAGE.exists())

        if not INPUT_IMAGE.exists():
            raise FileNotFoundError("Input image not found!")

        if not MODEL_PATH.exists():
            raise FileNotFoundError("YOLOv5 model not found!")

        command = [
            sys.executable,
            "detect.py",
            "--weights", str(MODEL_PATH),
            "--imgsz", "416",
            "--conf-thres", "0.5",
            "--source", str(INPUT_IMAGE),
            "--project", str(YOLO_DIR / "runs" / "detect"),
            "--name", "flask_prediction",
            "--exist-ok"
        ]

        result = subprocess.run(command, cwd=str(YOLO_DIR), capture_output=True, text=True)

        print("YOLO Output:")
        print(result.stdout)
        print("YOLO Errors:")
        print(result.stderr)

        if result.returncode != 0:
            raise RuntimeError("YOLOv5 detection failed!")

        output_path = OUTPUT_DIR / INPUT_IMAGE.name

        if not output_path.exists():
            raise FileNotFoundError(f"Prediction output not found: {output_path}")

        encoded_image = encodeImagetoBase64(str(output_path))

        return jsonify({"image": encoded_image.decode("utf-8")})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/live", methods=["GET"])
@cross_origin()
def detectLive():
    try:
        if not MODEL_PATH.exists():
            raise FileNotFoundError("YOLOv5 model not found!")

        command = [
            sys.executable,
            "detect.py",
            "--weights", str(MODEL_PATH),
            "--imgsz", "416",
            "--conf-thres", "0.5",
            "--source", "0"
        ]

        subprocess.Popen(command, cwd=str(YOLO_DIR))
        return "Camera starting!"

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    download_model()
    app.run(host="0.0.0.0", port=8080, debug=True, use_reloader=False)