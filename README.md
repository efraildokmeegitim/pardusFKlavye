# Pardus F Klavye

Pardus GNU/Linux ve Windows üzerinde çalışan, **TS 2117 / ISO-TR Türkçe F Klavye** öğrenme, hız geliştirme ve **Adalet Bakanlığı Zabıt / İcra / CTE Katipliği 3 Dakika Sınav Simülasyonu** masaüstü uygulaması.

## Hemen İndir ve Çalıştır (Pardus & Windows)

Hazır paketlenmiş sürümleri buradan indirebilirsiniz:
👉 **[En Güncel Sürümü İndir (GitHub Releases)](https://github.com/efraildokmeegitim/pardusFKlavye/releases/latest)**

- **Pardus / Debian / Ubuntu:**
  1. `pardus-f-klavye_2.0.0_all.deb` dosyasını indirin.
  2. Çift tıklayarak Pardus Paket Kurucu ile kurun veya uçbirimde çalıştırın:
     ```bash
     sudo apt install ./pardus-f-klavye_2.0.0_all.deb
     ```
  3. Uygulamalar menüsünden **Pardus F Klavye**'yi açın (veya uçbirimde `pardus-f-klavye` yazın).

- **Windows 10 / 11:**
  1. `PardusFKlavye.exe` dosyasını indirin ve doğrudan çalıştırın (kurulum veya Python gerektirmez).
  2. Alternatif olarak kaynak koddan çalıştırmak için `start_windows.bat` dosyasına çift tıklayabilirsiniz.

## Öne Çıkan Özellikler

- **Sanal F Klavye Modu (Pardus & Windows):** Sistem klavye düzenini değiştirmeden (fiziksel Q klavye ile bile) donanım tarama kodlarını doğrudan Türkçe F Klavyeye çevirir. İsterseniz **Sistem F Klavyesi** moduna (`setxkbmap tr f` veya Windows Türkçe F) geçebilirsiniz.
- **24 Aşamalı Müfredat + 6 Hece/Ritim Antrenmanı:** Temel sıradan (`A` ve `K` kabartma tuşları) başlayarak üst sıra, alt sıra, büyük harfler (karşı el Shift tekniği), sayılar, noktalama, Türkçe ekler ve hız metinleri.
- **20 Hız Çalışması & 380 Resmi Adalet Bakanlığı Sınav Metni:** 1/3/5/10 dakikalık hız testleri ile Zabıt (190), İcra (100) ve CTE (90) Katipliği sınav metinleri (yıl ve arama filtreli).
- **İki Pencere Sınav, Sesli Dikte, Metronom & Hayalet İmleç:** Komisyon sınavlarına birebir hazırlık araçları.
- **Kelime Yağmuru Oyunu, Rozetler & Çoklu Profil:** Sınıf/ev kullanımı için ayrı öğrenci profilleri, günlük çalışma hedefi ve PDF/CSV karne dışa aktarma.
- **Kalıcı Ek Metinler Kütüphanesi:** `.txt`, `.json` ve `.pdf` dosyalarından veya yapıştırarak kalıcı ek metinler ekleyin.
- **Erişilebilirlik:** Koyu, Açık ve Yüksek Kontrast tema ile ayarlanabilir harf aralığı ve Odak Satırı modu.

## Kaynak Koddan Çalıştırma ve Geliştirme

```bash
python3 run.py
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v
bash packaging/build_deb.sh
```
