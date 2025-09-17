from flask import Flask, render_template, request, send_file
from rembg import remove
from PIL import Image, ImageFilter
import io
import os

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/images')
def images():
    return render_template('images.html')

@app.route('/audio')
def audio():
    return render_template('audio.html')

@app.route('/excel')
def excel():
    return render_template('excel.html')


@app.route('/process/image', methods=['POST'])
def process_image():
    try:
        if 'image' not in request.files:
            return 'No image uploaded', 400

        image_file = request.files['image']
        operation = request.form.get('operation')
        output_format = request.form.get('format', 'PNG')

        img = Image.open(image_file)

        if operation == 'remove_bg':
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            buf.seek(0)
            output = remove(buf.read())
            img = Image.open(io.BytesIO(output))
        elif operation == 'blur':
            img = img.filter(ImageFilter.BLUR)
        elif operation == 'sharpen':
            img = img.filter(ImageFilter.SHARPEN)
        elif operation == 'contour':
            img = img.filter(ImageFilter.CONTOUR)
        else:
            return 'Invalid operation', 400

        output_buf = io.BytesIO()
        fmt = output_format.upper()
        if fmt in ['JPG', 'JPEG']:
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')
            img.save(output_buf, format='JPEG')
        else:
            img.save(output_buf, format=fmt)

        output_buf.seek(0)
        return send_file(
            output_buf,
            mimetype=f'image/{output_format.lower()}',
            as_attachment=True,
            download_name=f'processed_image.{output_format.lower()}'
        )
    except Exception as e:
        import traceback; traceback.print_exc()
        return 'Internal server error', 500


@app.route('/process/audio', methods=['POST'])
def process_audio():
    from pydub import AudioSegment
    try:
        if 'audio' not in request.files:
            return 'No audio uploaded', 400
        audio_file = request.files['audio']
        fmt = request.form.get('format')
        audio = AudioSegment.from_file(audio_file)
        buf = io.BytesIO()
        audio.export(buf, format=fmt)
        buf.seek(0)
        return send_file(
            buf,
            mimetype=f'audio/{fmt}',
            as_attachment=True,
            download_name=f'converted_audio.{fmt}'
        )
    except Exception as e:
        import traceback; traceback.print_exc()
        return 'Internal server error', 500


@app.route('/process/excel', methods=['POST'])
def process_excel():
    import pandas as pd
    try:
        if 'excel' not in request.files:
            return 'No excel uploaded', 400
        excel_file = request.files['excel']
        fmt = request.form.get('format')
        df = pd.read_excel(excel_file)
        buf = io.BytesIO()
        if fmt == 'csv':
            df.to_csv(buf, index=False)
            mimetype = 'text/csv'
            ext = 'csv'
        elif fmt == 'xlsx':
            df.to_excel(buf, index=False, engine='openpyxl')
            mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            ext = 'xlsx'
        elif fmt == 'ods':
            df.to_excel(buf, index=False, engine='odf')
            mimetype = 'application/vnd.oasis.opendocument.spreadsheet'
            ext = 'ods'
        else:
            return 'Invalid format', 400
        buf.seek(0)
        return send_file(
            buf,
            mimetype=mimetype,
            as_attachment=True,
            download_name=f'converted_sheet.{ext}'
        )
    except Exception as e:
        import traceback; traceback.print_exc()
        return 'Internal server error', 500

if __name__ == '__main__':
    app.run(debug=True)