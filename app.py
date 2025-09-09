import os
import json
import uuid
import requests
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from dotenv import load_dotenv
from config import ADMIN_PASSWORD

# .env dosyasındaki API anahtarını yükle
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

# Flask uygulamasını başlat ve session için gizli anahtar belirle
app = Flask(__name__)
app.secret_key = 'cok-gizli-bir-anahtar-olusturun-lutfen' # Burayı mutlaka değiştirin!

LICENSE_FILE = 'licenses.json'

# --- GÜNCELLENEN KISIM ---
# Prompt'u, AI'dan tam analiz yapmasını ama çıktı olarak SADECE istediğimiz
# son iki bölümü vermesini isteyecek şekilde güncelledik.
PROMPT_TEMPLATE = """
Sen profesyonel bir maç analiz uzmanı ve yapay zekâ destekli bahis tahmin motorusun.
Görev: şuan oynanan {team1} vs {team2} maçını analiz et.
Hazırlık maçlarını hariç tut, yalnızca resmi maçları değerlendir.
Çıktını aşağıdaki formatta ver:
Maç Başlığı
'{team1} vs {team2}:
Güncellenmiş Derin Maç Analizi'
Takım İstatistikleri (Ev/Deplasman)
Topla oynama %
Maç başı şut / isabetli şut
Maç başı korner (kazanılan / verilen)
Atılan / yenilen gol
xG / xGA
Kartlar & fauller (varsa)
Karşılaştırmalı Performans Tablosu
Galibiyet oranı
Atılan gol / maç
Yenilen gol / maç
Gol yememe oranı
Karşılıklı gol %
Beklenen gol (xG)
Beklenen yenilen gol (xGA)
Maç başı şut
İsabetli şut
Toplam korner
Her satırda hangi takım üstün onu işaretle (✔️, ⚠️, ⏺️ vb).
Analiz Grafikleri
Radar grafiği veya mermaid tabanlı görselleştirme ile hücum/savunma farklarını göster.
Sözel Yorum
Kısa bir özet: 'Bu veriler ışığında X takımın hücum gücü ön plana çıkıyor, Y takım savunmada zorlanıyor.' gibi.
Risk-Matrix Karnesi
Bahis türü
Veri desteği
Güven yüzdesi
Risk seviyesi (Düşük / Orta / Yüksek)
Yorum
Skor (%) tahmini
SKORION Sonuç Tablosu
Sonuçta iki takımında tahmini skorunu yazdırırmısın?
En güçlü 2 tahmini seç ve % ihtimalini yaz.
Eğer verilerde çelişki varsa, yanına uyarı ekle: '⚠️ Bu bahis riskli çünkü X verisi Y ile çelişiyor.'
Son Değerlendirme
Tek cümlelik net bir yorum:
'Bu maçta veri tutarsızlıkları nedeniyle X bahsinde dikkatli olunmalı. Alternatif olarak Y daha güvenli görünmektedir
"""

# --- Lisans Veri Yönetimi Fonksiyonları ---
def load_licenses():
    if not os.path.exists(LICENSE_FILE):
        return {}
    with open(LICENSE_FILE, 'r') as f:
        return json.load(f)

def save_licenses(licenses):
    with open(LICENSE_FILE, 'w') as f:
        json.dump(licenses, f, indent=4)

# --- Kullanıcı Rotaları ---

@app.route('/')
def home():
    if 'license_key' not in session:
        return redirect(url_for('login'))
    
    licenses = load_licenses()
    user_data = licenses.get(session['license_key'])
    if not user_data:
        session.clear()
        return redirect(url_for('login'))
        
    return render_template('index.html', coins=user_data['coins'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        license_key = request.form.get('license_key')
        licenses = load_licenses()
        if license_key in licenses:
            session['license_key'] = license_key
            return redirect(url_for('home'))
        else:
            flash('Geçersiz lisans anahtarı!', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Başarıyla çıkış yapıldı.', 'success')
    return redirect(url_for('login'))

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'license_key' not in session:
        return jsonify({'error': 'Lütfen önce lisans anahtarınızla giriş yapın.'}), 401

    license_key = session['license_key']
    licenses = load_licenses()
    user_data = licenses.get(license_key)

    if not user_data or user_data['coins'] <= 0:
        return jsonify({'error': 'Analiz hakkınız (coin) kalmadı.'}), 403

    user_data['coins'] -= 1
    save_licenses(licenses)

    try:
        data = request.json
        team1, team2 = data['team1'], data['team2']
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"
        formatted_prompt = PROMPT_TEMPLATE.format(team1=team1, team2=team2)
        payload = {"contents": [{"parts": [{"text": formatted_prompt}]}]}
        api_response = requests.post(url, json=payload)
        api_response.raise_for_status()
        response_data = api_response.json()

        if 'candidates' in response_data and response_data['candidates']:
            # --- GÜNCELLENEN KISIM ---
            # Artık metin ayıklamaya gerek yok, API'den gelen yanıt doğrudan kullanıcıya gönderilebilir.
            analysis_text = response_data['candidates'][0]['content']['parts'][0]['text']
            return jsonify({'analysis': analysis_text, 'remaining_coins': user_data['coins']})
        else:
            user_data['coins'] += 1 # Başarısız analizde coini iade et
            save_licenses(licenses)
            return jsonify({'error': 'API yanıtı alınamadı, hakkınız iade edildi.', 'remaining_coins': user_data['coins']}), 500

    except Exception as e:
        user_data['coins'] += 1 # Hata durumunda coini iade et
        save_licenses(licenses)
        return jsonify({'error': str(e), 'remaining_coins': user_data['coins']}), 500

# --- Admin Rotaları (DEĞİŞİKLİK YOK) ---

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == ADMIN_PASSWORD:
            session['is_admin'] = True
            return redirect(url_for('admin_panel'))
        else:
            flash('Yanlış şifre!', 'danger')
    return render_template('admin_login.html')

@app.route('/admin/panel')
def admin_panel():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))
    
    licenses = load_licenses()
    return render_template('admin_panel.html', licenses=licenses)

@app.route('/admin/create_license', methods=['POST'])
def create_license():
    if not session.get('is_admin'): return jsonify({'error': 'Yetkisiz erişim'}), 403
    coins = int(request.form.get('coins', 10))
    new_key = str(uuid.uuid4()).upper()
    licenses = load_licenses()
    licenses[new_key] = {"coins": coins}
    save_licenses(licenses)
    flash(f'{new_key} anahtarı {coins} coin ile oluşturuldu!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/add_coins', methods=['POST'])
def add_coins():
    if not session.get('is_admin'): return jsonify({'error': 'Yetkisiz erişim'}), 403
    license_key = request.form.get('license_key')
    coins_to_add = int(request.form.get('coins_to_add', 0))
    licenses = load_licenses()
    if license_key in licenses:
        licenses[license_key]['coins'] += coins_to_add
        save_licenses(licenses)
        flash(f'{license_key} anahtarına {coins_to_add} coin eklendi.', 'success')
    else:
        flash('Lisans anahtarı bulunamadı!', 'danger')
    return redirect(url_for('admin_panel'))
    
@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    app.run(debug=True, port=5001)