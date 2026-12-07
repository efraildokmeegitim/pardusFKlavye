# Pardus F Klavye

Pardus GNU/Linux ve Windows üzerinde çalışan, **TS 2117 / ISO-TR Türkçe F Klavye** öğrenme, hız geliştirme ve **Adalet Bakanlığı Zabıt / İcra / CTE Katipliği 3 Dakika Sınav Simülasyonu** masaüstü uygulaması.

## Öne Çıkan Özellikler

- **Sanal F Klavye Modu (Pardus & Windows):** Sistem klavye düzenini değiştirmeden (fiziksel Q klavye ile bile) donanım tarama kodlarını doğrudan Türkçe F Klavyeye çevirir. İsterseniz **Sistem F Klavyesi** moduna (`setxkbmap tr f` veya Windows Türkçe F) geçebilirsiniz.
- **24 Aşamalı Müfredat:** Temel sıradan (`A` ve `K` kabartma tuşları) başlayarak üst sıra, alt sıra, büyük harfler (karşı el Shift tekniği), sayılar, noktalama ve Türkçe hız metinlerine kadar 6 modül.
- **20 Hız Çalışması & 380 Resmi Adalet Bakanlığı Sınav Metni:** 1/3/5/10 dakikalık hız testleri ile Zabıt (190), İcra (100) ve CTE (90) Katipliği sınav metinleri (yıl ve arama filtreli).
- **Kalıcı Ek Metinler Kütüphanesi:** `.txt`, `.json` ve `.pdf` dosyalarından veya yapıştırarak kalıcı ek metinler ekleyin; pratik veya 3 dakikalık sınav modunda çalışın.
- **Canlı Parmak ve Klavye Rehberi:** Her harf için hangi parmağın kullanılacağını renk kodlarıyla gösteren etkileşimli klavye ve el rehberi.
- **Tuş Isı Haritası ve Akıllı Zayıf Tuş Antrenmanı:** SQLite veritabanında tuş bazlı doğruluk ve tepki süresini takip eder; zayıf tuşlarınıza özel Türkçe alıştırmalar üretir.

## Pardus / Linux Kurulumu ve Çalıştırma

```bash
python3 run.py
```

Pardus `.deb` paketi oluşturma ve kurulum:

```bash
bash packaging/build_deb.sh
sudo apt install ./dist/pardus-f-klavye_1.0.0_all.deb
```

## Windows Kurulumu ve Çalıştırma

1. Python 3.10+ kurun (`python.org`).
2. `start_windows.bat` dosyasına çift tıklayın (gerekirse `PyQt6` paketini otomatik kurar ve uygulamayı başlatır).
3. Tek dosyalık `.exe` üretmek için: `packaging\build_windows.bat`

## Testleri Çalıştırma

```bash
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v
```
