# Pardus F Klavye

Pardus GNU/Linux için geliştirilmiş, **TS 2117 / ISO-TR Türkçe F Klavye** öğrenme, hız geliştirme ve **Zabıt Katipliği 3 Dakika Sınav Simülasyonu** masaüstü uygulaması.

## Öne Çıkan Özellikler

- **Sanal F Klavye Modu:** Sistem klavye düzenini değiştirmeden (fiziksel Q klavye ile bile) donanım tarama kodlarını doğrudan Türkçe F Klavyeye çevirir. Dilerseniz **Sistem F Klavyesi** moduna (`setxkbmap tr f`) geçebilirsiniz.
- **24 Aşamalı Müfredat:** Temel sıradan (`A` ve `K` kabartma tuşları) başlayarak üst sıra, alt sıra, büyük harfler (karşı el Shift tekniği), sayılar, noktalama ve Türkçe hız metinlerine kadar 6 modül.
- **Canlı Parmak ve Klavye Rehberi:** Her harf için hangi parmağın kullanılacağını renk kodlarıyla gösteren etkileşimli klavye ve el rehberi.
- **Zabıt Katipliği 3 Dakika Sınavı:** 90 net kelime barajı ve kelime bazlı hata hesaplamasıyla gerçekçi sınav simülasyonu.
- **Tuş Isı Haritası ve Akıllı Zayıf Tuş Antrenmanı:** SQLite veritabanında tuş bazlı doğruluk ve tepki süresini takip eder; zayıf olduğunuz tuşlara özel Türkçe alıştırmalar üretir.
- **Koyu / Açık Tema ve Tuş Sesleri:** Pardus masaüstüyle uyumlu modern arayüz.

## Çalıştırma

```bash
python3 run.py
```

## Testleri Çalıştırma

```bash
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v
```

## Pardus `.deb` Paketi Oluşturma

```bash
bash packaging/build_deb.sh
sudo apt install ./dist/pardus-f-klavye_1.0.0_all.deb
```
