"""24 aşamalı Türkçe F Klavye müfredatı, hız testleri, Zabıt Katipliği sınav metinleri
ve zayıf tuşlara özel adaptif alıştırma üreteci.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Sequence


@dataclass(frozen=True)
class Lesson:
    id: str
    number: int
    module: str
    title: str
    description: str
    new_keys: List[str]
    target_wpm: int
    target_accuracy: float
    text: str


MODULES: List[str] = [
    "1. Modül: Temel Sıra",
    "2. Modül: Üst Sıra",
    "3. Modül: Alt Sıra",
    "4. Modül: Büyük Harfler & Shift",
    "5. Modül: Sayılar & Noktalama",
    "6. Modül: Türkçe Hız & Akıcılık",
]


LESSONS: List[Lesson] = [
    # --- 1. Modül: Temel Sıra (u i e a ü t k m l y ş x) ---
    Lesson(
        id="m1_l1",
        number=1,
        module=MODULES[0],
        title="İşaret Parmakları: A ve K",
        description="Temel sıranın kabartmalı odak tuşları A (sol) ve K (sağ) ile el konumunu sabitleyin.",
        new_keys=["a", "k"],
        target_wpm=15,
        target_accuracy=94.0,
        text=(
            "aa kk ak ka aka kak aak kka akak kaka ak ka aak kka aa kk ak ka "
            "akak kaka aka kak aak kka kaak akak kk aa ak ka aka kak akak kaka "
            "aa kk ak ka aak kka aka kak akak kaka kaak akak aa kk ak ka aka kak "
            "aak kka akak kaka ak ka aa kk akak kaka aka kak kaak akak aak kka "
            "aa kk ak ka aka kak akak kaka aak kka kaak akak ak ka aa kk aka kak"
        ),
    ),
    Lesson(
        id="m1_l2",
        number=2,
        module=MODULES[0],
        title="Orta Parmaklar: E ve M",
        description="Sol orta parmak E ve sağ orta parmak M tuşlarını temel sıraya ekleyin.",
        new_keys=["e", "m"],
        target_wpm=18,
        target_accuracy=94.0,
        text=(
            "ae km em me ekmek kem ekme keke meme emek kame meke ekme ekmek "
            "kem emek keke meke aem kme emme akma ekme kama mama keme ekmek "
            "kame emek meme keke ekme akma kama meke kem ekmek emek meke akma "
            "keke meme kama emek ekmek ekme kame akma meke kem mama keme ekmek "
            "ae km em me ekmek emek kame meke akma keke meme kem ekme ekmek"
        ),
    ),
    Lesson(
        id="m1_l3",
        number=3,
        module=MODULES[0],
        title="Yüzük Parmakları: İ ve L",
        description="Sol yüzük parmağı İ ve sağ yüzük parmağı L ile akıcı heceler kurun.",
        new_keys=["i", "l"],
        target_wpm=20,
        target_accuracy=94.0,
        text=(
            "il li iki elma ilke kale kilim aile kalem mali ikili emlak ilim kamil "
            "ilkel alim lime ekim ilik kelek elik meal imla kile mile lale elek "
            "ilke kalem kilim aile elma mali iki ikili emlak ilim kamil lime ekim "
            "ilkel alim kale lale elek imla meal kile ilik aile kalem kilim elma "
            "ilke mali ikili emlak ilim kamil ilkel alim lime lale elek kalem kilim"
        ),
    ),
    Lesson(
        id="m1_l4",
        number=4,
        module=MODULES[0],
        title="Serçe Parmaklar: U, Y ve Ş",
        description="Sol serçe U ile sağ serçe Y ve Ş tuşlarıyla temel sırayı genişletin.",
        new_keys=["u", "y", "ş"],
        target_wpm=22,
        target_accuracy=93.0,
        text=(
            "uy şu uyu şule kuyu yemiş şekil uyku şayia kulak eşik uyuşuk şaka "
            "kuşak yayla uyuşma yama şaşma yelek kuşku şayak uyumak "
            "şule kuyu uyku kulak eşik yemiş şekil uyuşuk şaka kuşak yayla şayak "
            "uyumak yama şaşma uyum uyuşma yelek kuşku şule kuyu uyku kulak "
            "şayia eşik yemiş şekil uyuşuk şaka kuşak yayla uyuşma uyumak şayak"
        ),
    ),
    Lesson(
        id="m1_l5",
        number=5,
        module=MODULES[0],
        title="İç Uzatma: Ü, T ve X",
        description="İşaret parmaklarının iç uzatması Ü ve T ile tüm temel sırayı tamamlayın.",
        new_keys=["ü", "t", "x"],
        target_wpm=25,
        target_accuracy=93.0,
        text=(
            "tüm ümit kütük tatil tüylü yemekli etki ütü taklit tekil yetki tüllü "
            "tüketim kütle tümel üşütme iletişim tekmeleme taktik temelli yetim "
            "tütme kümeleme ümitli tatil kütük tüylü etki ütü taklit tekil yetki "
            "tüllü tüm tüketim kütle tümel üşütme iletişim taktik temelli yetim "
            "tütme ümitli kütük tatil tüylü yemekli etki taklit tekil yetki ütü"
        ),
    ),
    Lesson(
        id="m1_l6",
        number=6,
        module=MODULES[0],
        title="Temel Sıra Ustalaşma",
        description="Sadece temel sıra tuşlarından oluşan anlamlı Türkçe kelime ve öbeklerle hızlanın.",
        new_keys=[],
        target_wpm=28,
        target_accuracy=95.0,
        text=(
            "ali elma al kemal ekmek ye ümit kalemi tut leyla kilim al şule ütü "
            "ekle aileme yemek iletişimi ilet kamil tatil eyle tüylü yelek al "
            "metal maket temel etki yetki taklit tekil tüketim kütle tümel "
            "kalem kutu kilim tut leyla elma al ekmek ye kemal ütü ekle iki "
            "klima ile yat şule kilim al emel tatil eyle ümit kalemi tut"
        ),
    ),
    # --- 2. Modül: Üst Sıra (f g ğ ı o d r n h p q w) ---
    Lesson(
        id="m2_l1",
        number=7,
        module=MODULES[1],
        title="Üst İşaret Parmakları: O, D, I ve R",
        description="Temel sıradan ayrılıp hemen geri dönerek O, D, I ve R tuşlarına uzanın.",
        new_keys=["o", "d", "ı", "r"],
        target_wpm=26,
        target_accuracy=93.0,
        text=(
            "or od ır dır dar kır kor doruk ortak radar kırık ordu ortaklık "
            "dirlik kırıntı doktor motor oda orman orak kural durak kurak ortak "
            "doruk radar kırık ordu dirlik doktor motor oda orman orak kural "
            "durak kurak ortaklık kırıntı dırdır kırlık odalık ordular doktorlar "
            "ortaklar radarlar doruklar kırıklar kurallar duraklar ormanlar"
        ),
    ),
    Lesson(
        id="m2_l2",
        number=8,
        module=MODULES[1],
        title="Üst Orta Parmaklar: Ğ ve N",
        description="Türkçe metinlerin sık kullanılan harfi N ve yumuşak G (Ğ) ile ritim yakalayın.",
        new_keys=["ğ", "n"],
        target_wpm=28,
        target_accuracy=93.0,
        text=(
            "an en in on yağ dağ bağ çağrı eğri iğne öğle düğün nanenin alanı "
            "neden yoğun yağmur doğan dağlar bağlar yağmurun ardından aydınlanan "
            "alanlar inanan insanlar eğitmen öğrenen düğümler iğneler öğlen "
            "doğru oran neden yoğun yağmur dağ bağ yağmur alan neden iğne öğle "
            "düğün doğan dağlar bağlar nanenin alanı yoğun yağmur doğan günler"
        ),
    ),
    Lesson(
        id="m2_l3",
        number=9,
        module=MODULES[1],
        title="Üst Yüzük Parmakları: G ve H",
        description="Sol yüzük parmağıyla G ve sağ yüzük parmağıyla H tuşlarını hedefleyin.",
        new_keys=["g", "h"],
        target_wpm=30,
        target_accuracy=93.0,
        text=(
            "gül gün gör gel hak han harf hedef gergin haber hırka gölge geh "
            "hangi rehber gelenek gönül günah hafif hakem hamle harika hayal "
            "gemi genç geniş gerçek gerek giriş gölge gül gün gör gel hak han "
            "harf hedef gergin haber hırka rehber gelenek gönül hafif hakem "
            "hamle harika hayal gemi genç geniş gerçek gerek giriş rehberlik"
        ),
    ),
    Lesson(
        id="m2_l4",
        number=10,
        module=MODULES[1],
        title="Üst Serçe Parmaklar: F, P, Q ve W",
        description="Sol serçe F ve sağ serçe P tuşlarını, ayrıca yabancı teknik tuşlar Q ve W'yi tanıyın.",
        new_keys=["f", "p", "q", "w"],
        target_wpm=30,
        target_accuracy=92.0,
        text=(
            "far fakir fikir fırtına pay para plan program pınar qatar watt web "
            "fener parkur profil fark fayda formül fuar paket pamuk pano parça "
            "pardus park parmak pazar pencere perde plan puan pusula fener "
            "parkur profil far fakir fikir fırtına pay para plan program pınar "
            "paket pamuk pano parça pardus park parmak pazar pencere perde"
        ),
    ),
    Lesson(
        id="m2_l5",
        number=11,
        module=MODULES[1],
        title="Temel ve Üst Sıra Birleşimi",
        description="Temel ve üst sıradaki tüm harflerle akıcı cümleler yazın.",
        new_keys=[],
        target_wpm=34,
        target_accuracy=94.0,
        text=(
            "pardus özgür yazılım dünyasında kararlı güvenli ve hızlı bir "
            "işletim sistemi olarak parlar düzenli pratik yapan öğrenciler her "
            "gün daha rahat yazar parmaklar temel sıradan üst sıraya uzanır ve "
            "hemen yuvasına döner ortak akıl planlı program ve yoğun emek "
            "kalıcı başarı getirir pardus ortamında günlük eğitim devam eder"
        ),
    ),
    # --- 3. Modül: Alt Sıra (< j ö v c ç z s b . ,) ---
    Lesson(
        id="m3_l1",
        number=12,
        module=MODULES[2],
        title="Alt İşaret ve Orta: V, C, Ç, Z ve S",
        description="Alt sıranın en sık kullanılan sesleri V, C, Ç, Z ve S ile dengeyi koruyun.",
        new_keys=["v", "c", "ç", "z", "s"],
        target_wpm=32,
        target_accuracy=93.0,
        text=(
            "var ver can cam çay çam saz söz yaz ses çiçek sıcak vazife zamanı "
            "seçkin cesur sevinç vakit varlık vatan veri verim vicdan vize "
            "zaman zarf zayıf zeki zemin zengin zeytin zihin zincir zirve "
            "sıcak sınıf sınır sıra silgi simge sistem soğuk sokak soluk sonuç "
            "çaba çağrı çalışma çanta çekirdek çeşit çevre çizgi çocuk çözüm"
        ),
    ),
    Lesson(
        id="m3_l2",
        number=13,
        module=MODULES[2],
        title="Alt Yüzük ve Serçe: Ö, B, J, . ve ,",
        description="Ö, B ve J harfleriyle birlikte nokta ve virgül kullanımını otomatikleştirin.",
        new_keys=["ö", "b", "j", ".", ","],
        target_wpm=34,
        target_accuracy=93.0,
        text=(
            "öz, söz, göz, öbek, bir, bilgi, bilim, jale, jeton. bugün hava "
            "güzel, rüzgar hafif. öbek, ödül, öğle, öğrenci, öğretmen, ölçü, "
            "ömür, önem, öneri, örnek, örtü, öykü, özel, özlem. bağ, bakım, "
            "balık, barış, başarı, bayrak, bebek, belge, benzer, beyaz, bilgi, "
            "bilim, birey, birlik, bitki. jandarma, jel, jeton, jüri, proje."
        ),
    ),
    Lesson(
        id="m3_l3",
        number=14,
        module=MODULES[2],
        title="Tam Alfabe Akışı",
        description="Türkçe alfabenin 29 harfini de içeren dengeli cümlelerle parmak geçişlerini hızlandırın.",
        new_keys=[],
        target_wpm=38,
        target_accuracy=95.0,
        text=(
            "pijamalı hasta yağız şoföre çabucak güvendi. f klavye türkçe ses "
            "yapısına uygun tasarlanmıştır. bahçedeki yaşlı ağaçların gölgesinde "
            "oturan öğrenciler, yeni kitaplarını dikkatle inceleyip notlar aldı. "
            "sabah rüzgarı pencereden içeri serin bir koku taşırken, masa "
            "başındaki çalışma sessiz ve verimli bir tempoyla devam ediyordu."
        ),
    ),
    # --- 4. Modül: Büyük Harfler & Shift ---
    Lesson(
        id="m4_l1",
        number=15,
        module=MODULES[3],
        title="Sağ Shift ile Sol El Büyük Harfleri",
        description="Sol el harflerini büyütürken sağ serçe parmağınızla Shift tuşuna basın.",
        new_keys=["F", "G", "Ğ", "I", "O", "U", "İ", "E", "A", "Ü", "J", "Ö", "V", "C", "Ç"],
        target_wpm=32,
        target_accuracy=94.0,
        text=(
            "Ankara, İstanbul, İzmir, Edirne, Erzurum, Adana, Antalya, Aydın, "
            "Ordu, Uşak, Isparta, Çanakkale, Gaziantep, Eskişehir, Elazığ, "
            "Afyonkarahisar, Amasya, Artvin, Çorum, Giresun, Gümüşhane, Iğdır, "
            "Osmaniye, Ürgüp, Ödemiş, Van, Yalova, Ceyhan, Çankırı, Erzincan, "
            "Adıyaman, Ağrı, Aksaray, Ardahan, Uğurlu, İnebolu, Edremit, Ayvalık."
        ),
    ),
    Lesson(
        id="m4_l2",
        number=16,
        module=MODULES[3],
        title="Sol Shift ile Sağ El Büyük Harfleri",
        description="Sağ el harflerini büyütürken sol serçe parmağınızla Shift tuşuna basın.",
        new_keys=["D", "R", "N", "H", "P", "T", "K", "M", "L", "Y", "Ş", "Z", "S", "B"],
        target_wpm=32,
        target_accuracy=94.0,
        text=(
            "Türkiye, Pardus, Konya, Samsun, Trabzon, Mersin, Malatya, Bursa, "
            "Denizli, Hatay, Rize, Şanlıurfa, Kayseri, Kocaeli, Manisa, Mardin, "
            "Muğla, Muş, Nevşehir, Niğde, Sakarya, Siirt, Sinop, Sivas, Tekirdağ, "
            "Tokat, Tunceli, Yozgat, Zonguldak, Bartın, Batman, Bayburt, Bilecik, "
            "Bingöl, Bitlis, Bolu, Burdur, Diyarbakır, Düzce, Hakkari, Karaman."
        ),
    ),
    Lesson(
        id="m4_l3",
        number=17,
        module=MODULES[3],
        title="Özel İsimler ve Başlıklar",
        description="Büyük ve küçük harf geçişlerini kesintisiz ve doğru Shift tekniğiyle pekiştirin.",
        new_keys=[],
        target_wpm=38,
        target_accuracy=95.0,
        text=(
            "İhsan Sıtkı Yener tarafından geliştirilen Türk F Klavyesi, 1955 "
            "yılında standartlaşmıştır. Türkiye Bilimsel ve Teknolojik Araştırma "
            "Kurumu tarafından geliştirilen Pardus, Ankara ve İstanbul başta "
            "olmak üzere pek çok kurumda güvenle kullanılmaktadır. Mustafa Kemal "
            "Atatürk, bilimin ve aklın yol göstericiliğini daima vurgulamıştır."
        ),
    ),
    # --- 5. Modül: Sayılar & Noktalama ---
    Lesson(
        id="m5_l1",
        number=18,
        module=MODULES[4],
        title="Sayı Satırı: 1–5 (Sol El)",
        description="Sol el parmaklarıyla 1, 2, 3, 4 ve 5 rakamlarına bakmadan uzanın.",
        new_keys=["1", "2", "3", "4", "5"],
        target_wpm=30,
        target_accuracy=93.0,
        text=(
            "12 23 34 45 15 24 135 245 1923 1955 2025 14 Mayıs 25 Nisan 31 Mart "
            "42 adet 53 kişi 11 dosya 22 kalem 33 sayfa 44 satır 55 dakika. "
            "12345 54321 13245 24135 31425 45123 15234 21345. Madde 1, 2, 3, 4 "
            "ve 5 kapsamındaki 125 belge, 234 klasör ve 345 kayıt incelendi; "
            "15. sıradaki 42 numaralı evrak 25 günde tamamlandı."
        ),
    ),
    Lesson(
        id="m5_l2",
        number=19,
        module=MODULES[4],
        title="Sayı Satırı: 6–0 (Sağ El)",
        description="Sağ el parmaklarıyla 6, 7, 8, 9 ve 0 rakamlarını hatasız yazın.",
        new_keys=["6", "7", "8", "9", "0"],
        target_wpm=30,
        target_accuracy=93.0,
        text=(
            "67 78 89 90 60 79 806 970 1986 2007 2018 680 TL 790 metre 860 puan "
            "900 saniye 67890 09876 68790 76890 89670 90786. Toplantı 09.30 ile "
            "16.45 arasında, 708 numaralı salonda yapıldı. Toplam 670 adet "
            "kitap, 890 adet defter ve 960 adet kalem 78 okula teslim edildi; "
            "2026 yılı bütçesi 987.600 TL olarak onaylandı."
        ),
    ),
    Lesson(
        id="m5_l3",
        number=20,
        module=MODULES[4],
        title="Resmi Yazışma Noktalama İşaretleri",
        description="Soru işareti, tırnak, parantez, iki nokta ve kesme işaretini pratikleştirin.",
        new_keys=["?", "!", ":", ";", "(", ")", '"', "-"],
        target_wpm=32,
        target_accuracy=93.0,
        text=(
            'Madde 1: "F klavye nedir?" diye sordu; yanıt (kısaca) şuydu: '
            "Türkçe için en verimli düzen! Kurulun 2025/14 sayılı kararında "
            'şöyle denildi: "Tüm birimler -istisnasız olarak- elektronik belge '
            'sistemine geçecektir." Peki, eğitim takvimi ne zaman başlıyor? '
            "Program (Pazartesi–Cuma, 09:00–17:00) her hafta güncellenir!"
        ),
    ),
    # --- 6. Modül: Türkçe Hız & Akıcılık ---
    Lesson(
        id="m6_l1",
        number=21,
        module=MODULES[5],
        title="Sık Kullanılan Türkçe Ekler ve Bağlaçlar",
        description="-ler, -lar, -dir, -lık, -yor gibi ekleri tek bir ritmik darbe halinde yazın.",
        new_keys=[],
        target_wpm=44,
        target_accuracy=95.0,
        text=(
            "çalışmalarımız değerlendirildi, hazırlıklarımız tamamlandı ve "
            "sonuçlar başarıyla paylaşıldı. öğrencilerimiz düzenli pratik "
            "yaptıkça yazım hızlarının belirgin biçimde arttığını görüyorlar. "
            "yapılan incelemeler sonucunda, doğruluk oranının korunmasının "
            "hızlanmaktan daha öncelikli olduğu ve kararlılığın kalıcı başarı "
            "sağladığı anlaşılmaktadır."
        ),
    ),
    Lesson(
        id="m6_l2",
        number=22,
        module=MODULES[5],
        title="Bilişim ve Pardus Terminolojisi",
        description="Linux, Pardus ve yazılım dünyasına ait Türkçe cümlelerde hız kazanın.",
        new_keys=[],
        target_wpm=46,
        target_accuracy=95.0,
        text=(
            "Pardus işletim sistemi; açık kaynak kodlu, kararlı, güvenli ve "
            "yerli kurumsal çözümler sunar. Kullanıcılar uçbirim üzerinden "
            "paket yöneticisini kullanarak yazılımları kolayca kurabilir, "
            "güncelleyebilir ve sistem güvenliğini yönetebilir. Özgür yazılım "
            "ekosisteminde dokümantasyon, topluluk desteği ve standartlara "
            "uyumluluk büyük önem taşır."
        ),
    ),
    Lesson(
        id="m6_l3",
        number=23,
        module=MODULES[5],
        title="Hukuk ve Büro Yazışmaları",
        description="Zabıt katipliği ve resmi kurum yazışmalarındaki uzun kelimelere alışın.",
        new_keys=[],
        target_wpm=50,
        target_accuracy=96.0,
        text=(
            "Dilekçede belirtilen hususlar çerçevesinde, ilgililerin beyanları "
            "tutanağa geçirilerek imza altına alındı. Dosya kapsamındaki tüm "
            "belgelerin incelenmesinin ardından, ilgili müdürlüklere gerekli "
            "müzekkerelerin yazılmasına ve tebligat işlemlerinin yasal süresi "
            "içerisinde tamamlanmasına oy birliğiyle karar verildi."
        ),
    ),
    Lesson(
        id="m6_l4",
        number=24,
        module=MODULES[5],
        title="Ustalık Sınavı: Akıcı Metin",
        description="Tüm becerilerinizi birleştirerek yüksek doğrulukla 55+ KDK hedefine ulaşın.",
        new_keys=[],
        target_wpm=55,
        target_accuracy=96.0,
        text=(
            "On parmak bakmadan yazma becerisi, düzenli pratik ve doğru parmak "
            "disipliniyle kazanılır. Türkçe F klavyede sesli harflerin sol "
            "elde, sık kullanılan sessiz harflerin sağ elde toplanması parmak "
            "yorgunluğunu azaltır ve yazım hızını belirgin biçimde artırır. "
            "Gözleriniz ekrandayken parmaklarınızın tuşları kendiliğinden "
            "bulması, düşüncelerinizi kesintisiz biçimde metne dökmenizi sağlar."
        ),
    ),
]


LESSON_BY_ID: Dict[str, Lesson] = {lesson.id: lesson for lesson in LESSONS}


SPEED_TEXTS: List[Dict[str, str]] = [
    {
        "id": "pardus_ozgur",
        "title": "Pardus ve Özgür Yazılım",
        "text": (
            "Pardus, TÜBİTAK ULAKBİM tarafından geliştirilen Debian tabanlı özgür ve açık kaynaklı bir GNU/Linux "
            "işletim sistemidir. Kurumsal ve bireysel kullanıcıların ihtiyaçlarına yönelik kararlı, güvenli ve "
            "yüksek performanslı bir masaüstü deneyimi sunar. Özgür yazılım felsefesi sayesinde kullanıcılar sistemi "
            "inceleyebilir, ihtiyaçlarına göre uyarlayabilir ve toplulukla paylaşabilir. Türkçe dil desteği ve yerel "
            "standartlara tam uyumuyla eğitim kurumlarında ve kamu kuruluşlarında yaygın olarak tercih edilmektedir. "
            "Masaüstü ortamında sunulan araçlar, belge yönetimi, ofis uygulamaları ve geliştirici kütüphaneleri "
            "birlikte uyum içinde çalışır. Paket yönetim sistemi sayesinde yazılımlar tek bir komuttan veya grafik "
            "arayüzlü mağazadan güvenle güncellenir. Topluluk katkılarıyla büyüyen bu ekosistem, yerli teknoloji "
            "üretiminin ve dijital bağımsızlığın en güçlü örneklerinden biridir."
        ),
    },
    {
        "id": "f_klavye_tarihi",
        "title": "Türk F Klavyesinin Doğuşu",
        "text": (
            "Türkçe F klavye, 1955 yılında İhsan Sıtkı Yener ve ekibinin Türkçedeki harf kullanım sıklıklarını "
            "bilimsel yöntemlerle analiz etmesi sonucunda geliştirilmiştir. Çalışmada yaklaşık otuz bin kelime "
            "incelenmiş, sesli harfler sol elde, en sık kullanılan sessiz harfler ise sağ elde dengeli biçimde "
            "konumlandırılmıştır. Bu bilimsel yerleşim sayesinde iki el arasında uyumlu bir iş bölümü oluşur, "
            "parmakların klavye üzerindeki kat ettiği mesafe kısalır ve uzun süreli yazımlarda bilek sağlığı korunur. "
            "On parmak tekniğiyle F klavye kullanan bir kişi, harflerin yerini zihninde aramak yerine yalnızca "
            "düşüncelerine odaklanır. Dünya daktilo ve klavye şampiyonalarında Türk sporcuların elde ettiği sayısız "
            "rekor, bu düzenin Türkçe için ne kadar verimli olduğunu defalarca kanıtlamıştır. Sabırlı pratikle "
            "herkes bu akıcı yazım ritmini kısa sürede kazanabilir."
        ),
    },
    {
        "id": "genclige_hitabe",
        "title": "Cumhuriyet ve Bilim",
        "text": (
            "Bilim ve akıl rehberliğinde ilerleyen toplumlar, karşılaştıkları her güçlüğü bilgi ve üretkenlikle "
            "aşmayı başarırlar. Genç nesillerin araştıran, sorgulayan ve özgürce üreten bireyler olarak yetişmesi "
            "geleceğin en sağlam güvencesidir. Her yeni gün, öğrenmeye açık zihinler için yeni keşiflerin ve kalıcı "
            "eserlerin kapısını aralar. Sabırla sürdürülen düzenli çalışma, en karmaşık becerileri bile doğal bir "
            "alışkanlığa dönüştürür. Tarih boyunca büyük değişimler, merak duygusunu yitirmeyen ve karşılaştığı "
            "sorunlara yapıcı çözümler üreten insanların omuzlarında yükselmiştir. Bilgiyi paylaşmak, eleştirel "
            "düşünceyi canlı tutmak ve emeğe değer vermek çağdaş uygarlığın ortak ilkeleridir. Her birey kendi "
            "alanında sorumluluk aldığında, toplumun ortak birikimi güçlenir ve kalıcı eserler ortaya çıkar. Bugün "
            "atılan her sağlam adım, yarının daha aydınlık ve üretken dünyasını inşa edecektir."
        ),
    },
    {
        "id": "turk_edebiyati",
        "title": "Anadolu'nun Sessiz Sabahı",
        "text": (
            "Sabahın ilk ışıkları yaylanın serin yamacına vurduğunda, taş evlerin bacalarından ince dumanlar yükselmeye "
            "başlardı. Uzakta çam ormanlarının arasından süzülen rüzgar, dere kenarındaki söğüt yapraklarını hafifçe "
            "titretirdi. Köy meydanındaki çeşmenin başında toplanan çocuklar, taze ekmek kokusunun eşliğinde okula "
            "doğru neşeyle yürürdü. Her mevsim kendine özgü renkler ve seslerle bu kadim coğrafyaya ayrı bir anlam katardı. "
            "Öğleye doğru güneş tepelerin üzerinden yükselirken, tarlalarda çalışanların türküleri vadinin "
            "sessizliğine karışırdı. Akşamüstü gölgeler uzadığında yaşlı çınarın altında demlenen çaylar içilir, "
            "günün yorgunluğu samimi sohbetlerle dağılırdı. Yıldızlar gökyüzünü süslemeye başladığında yaylada "
            "derin bir sükunet hakim olur, sabaha kadar sürecek tatlı bir serinlik bütün vadiyi sarardı. Zaman "
            "burada acele etmeden, doğanın kendi ölçülü ritmine ayak uydurarak akıp giderdi."
        ),
    },
    {
        "id": "bilim_teknoloji",
        "title": "Yapay Zeka ve Açık Standartlar",
        "text": (
            "Günümüz bilişim dünyasında açık standartlar, sistemlerin birbiriyle uyumlu ve sürdürülebilir biçimde "
            "çalışmasının temelini oluşturur. Veri güvenliği, şeffaflık ve erişilebilirlik ilkeleri, modern yazılım "
            "mühendisliğinin vazgeçilmez yapı taşlarıdır. Doğru tasarlanmış arayüzler kullanıcının bilişsel yükünü "
            "azaltır, odaklanmayı kolaylaştırır ve üretkenliği doğrudan artırır. Karmaşık algoritmaların günlük "
            "yaşamı kolaylaştırabilmesi için insan merkezli tasarım anlayışıyla birleşmesi gerekir. Açık kaynaklı "
            "araçlar, geliştiricilerin bilgi birikimini ortak bir havuzda toplamasına ve hataları hızla gidermesine "
            "imkan tanır. Böylece hem eğitimde hem de endüstride herkes için erişilebilir, denetlenebilir ve "
            "uzun ömürlü dijital çözümler ortaya çıkar. Geleceğin teknolojileri, şeffaf standartlar ve "
            "güçlü topluluk iş birliği sayesinde daha güvenilir bir temel üzerinde yükselecektir."
        ),
    },
    {
        "id": "tarih_istanbul",
        "title": "Boğazın İki Yakası",
        "text": (
            "İstanbul, iki kıtayı birbirine bağlayan eşsiz konumuyla binlerce yıldır farklı uygarlıklara ev sahipliği "
            "yapmış kadim bir şehirdir. Sabah vapurlarının martı seslerine karışan düdükleri, şehrin uyanışını "
            "haber verir. Tarihi yarımadanın dar sokaklarında yürürken yüzyıllar öncesinden kalma çeşmeler, camiler "
            "ve taş hanlar insanı geçmişe doğru bir yolculuğa çıkarır. Öte yandan modern kütüphaneler, kültür "
            "merkezleri ve üniversiteler bu köklü mirası geleceğe taşır. Gün batımında kızıl tonlara bürünen "
            "Boğaziçi suları, hem şehrin sakinlerine hem de dünyanın dört bir yanından gelen ziyaretçilere unutulmaz "
            "bir manzara sunar. Her semti ayrı bir hikaye anlatan bu büyük metropol, geçmiş ile bugünü aynı potada "
            "ustalıkla eritmeye devam etmektedir. Galata Kulesi'nden Haliç'e uzanan manzara, akşam ışıklarıyla "
            "birlikte bambaşka bir güzelliğe bürünür ve ziyaretçilerine şehrin bitmeyen enerjisini hissettirir."
        ),
    },
    {
        "id": "ergonomi_saglik",
        "title": "Klavye Başında Ergonomi ve Duruş",
        "text": (
            "Uzun süre bilgisayar başında çalışan bireyler için doğru oturuş pozisyonu ve ergonomi kuralları büyük "
            "önem taşır. Ekranın üst kenarı göz hizasında olmalı, sırt dik ve omuzlar gevşek bir biçimde desteklenmelidir. "
            "Dirseklerin yaklaşık doksan derecelik açı yapması ve bileklerin klavye üzerinde bükülmeden düz tutulması "
            "eklem sağlığını korur. F klavyede sık kullanılan harflerin temel sırada toplanması parmakların gereksiz "
            "uzanma hareketlerini azaltarak kas yorgunluğunu en aza indirir. Her kırk beş dakikalık yoğun çalışmanın "
            "ardından kısa bir mola verip gözleri uzağa odaklamak ve elleri hafifçe esnetmek verimliliği artırır. "
            "Sağlıklı bir çalışma düzeni, hem hızınızı hem de uzun vadeli konforunuzu güvence altına alır. Ayakların "
            "yere tam basması, uygun aydınlatma seçimi ve sessiz bir odaklanma ortamı da günlük performansınızı "
            "doğrudan yukarı taşıyan önemli unsurlar arasında yer alır."
        ),
    },
    {
        "id": "ekonomi_uretkenlik",
        "title": "Zaman Yönetimi ve Verimlilik",
        "text": (
            "Modern iş yaşamında zamanı verimli kullanabilmek, teknik bilgi kadar değerli bir yetkinliktir. "
            "Günlük görevleri öncelik sırasına koymak, dikkat dağıtıcı unsurları azaltmak ve tek bir işe odaklanmak "
            "üretkenliği belirgin biçimde yükseltir. Hızlı ve hatasız yazma becerisi de bu sürecin önemli bir "
            "parçasıdır; çünkü düşünceleri gecikmeden kayda geçirmek toplantı notlarından rapor yazımına kadar her "
            "alanda ciddi zaman kazandırır. Düzenli planlama yapan ekipler, hedeflerine daha az stresle ve daha "
            "yüksek kaliteyle ulaşır. Küçük ama istikrarlı iyileştirmeler, aylar içinde büyük bir verimlilik farkına "
            "dönüşür ve kurumsal başarıyı kalıcı kılar. Sabah saatlerinde zorlu görevleri tamamlamak, öğleden sonra "
            "ise iletişim ve değerlendirme işlerine ağırlık vermek zihinsel enerjiyi çok daha dengeli biçimde korur."
        ),
    },
    {
        "id": "doga_iklim",
        "title": "Ormanlar ve Su Döngüsü",
        "text": (
            "Yeryüzündeki yaşamın sürdürülebilirliği, orman ekosistemlerinin ve su kaynaklarının korunmasına doğrudan "
            "bağlıdır. Ağaç kökleri yağmur sularını toprağın derinliklerine süzerek yer altı su rezervlerini besler ve "
            "erozyonu önler. Aynı zamanda atmosferdeki karbonu tutarak iklim dengesinin korunmasında hayati bir rol "
            "üstlenirler. Bir orman yangınında yalnızca ağaçlar değil, o bölgedeki binlerce canlı türünün yaşam alanı "
            "da zarar görür. Bu nedenle doğayı korumak, atıkları azaltmak ve yenilenebilir enerji kaynaklarına yönelmek "
            "tüm toplumun ortak sorumluluğudur. Gelecek kuşaklara temiz bir çevre bırakmak için bugün atılacak her "
            "bilinçli adım yaşamsal değer taşımaktadır. Ağaçlandırma kampanyaları, geri dönüşüm projeleri ve su "
            "tasarrufu alışkanlıkları bir araya geldiğinde doğanın kendini yenileme gücü belirgin biçimde artar."
        ),
    },
    {
        "id": "egitim_okuma",
        "title": "Okuma Alışkanlığı ve Dil Zenginliği",
        "text": (
            "Düzenli kitap okuma alışkanlığı, bireyin kelime dağarcığını genişletir, ifade gücünü artırır ve farklı "
            "bakış açıları kazanmasını sağlar. Dilin inceliklerini kavrayan bir kişi, hem sözlü iletişimde hem de "
            "yazılı metinlerde düşüncelerini daha açık ve ikna edici biçimde aktarabilir. Özellikle klavye ile hızlı "
            "yazma çalışmaları sırasında zengin bir kelime bilgisine sahip olmak, kelimelerin zihinde bütün olarak "
            "tanınmasını kolaylaştırır. Romanlar, denemeler ve bilimsel makaleler okuyucuya hem yeni dünyaların "
            "kapısını açar hem de dikkat süresini güçlendirir. Her gün ayrılacak yirmi dakikalık okuma zamanı bile "
            "zihinsel gelişim üzerinde kalıcı ve olumlu etkiler bırakır. Farklı türlerde eserler okumak, hem "
            "empati yeteneğini derinleştirir hem de karmaşık metinleri hızla kavrama becerisini geliştirir."
        ),
    },
    {
        "id": "uzay_astronomi",
        "title": "Gökyüzüne Bakış ve Astronomi",
        "text": (
            "İnsanlık tarihinin en eski bilim dallarından biri olan astronomi, gece gökyüzündeki yıldızların hareketlerini "
            "gözlemleme merakıyla başlamıştır. Günümüzde gelişmiş teleskoplar ve uzay gözlemevleri sayesinde milyarlarca "
            "ışık yılı uzaklıktaki galaksilerin yapısı incelenebilmektedir. Güneş sistemimizdeki gezegenlerin yörüngeleri, "
            "uyduların yüzey özellikleri ve dış gezegen arayışları bilim insanlarına evrenin oluşumu hakkında eşsiz "
            "ipuçları sunar. Türkiye'de kurulan yüksek rakımlı gözlemevleri de uluslararası araştırmalara değerli "
            "veriler sağlamaktadır. Evreni anlama çabası, yalnızca bilimsel bilgiyi değil, aynı zamanda günlük hayatta "
            "kullandığımız pek çok ileri teknolojiyi de beraberinde getirmiştir. Uydu haberleşmesinden hassas "
            "konumlandırma sistemlerine kadar pek çok yenilik, gökyüzüne duyulan bu merakın somut birer ürünüdür."
        ),
    },
    {
        "id": "mimari_sanat",
        "title": "Geleneksel Türk Mimarisi",
        "text": (
            "Geleneksel Türk mimarisi, doğayla uyum, işlevsellik ve estetik denge ilkeleri üzerine kurulmuştur. "
            "Taş, ahşap ve tuğla gibi yerel malzemelerin ustalıkla kullanıldığı tarihi yapılar, bulundukları coğrafyanın "
            "iklim koşullarına kusursuz yanıt verir. Geniş saçaklar yaz sıcağında gölge sağlarken, kalın taş duvarlar "
            "kış soğuğunu dışarıda tutar. Avlulu ev düzeni ise aile yaşamına hem ferahlık hem de mahremiyet kazandırır. "
            "Selçuklu ve Osmanlı dönemlerinden günümüze ulaşan köprüler, medreseler ve kervansaraylar, mühendislik "
            "zekasının sanatla nasıl bütünleştiğini gözler önüne serer. Bu kültürel mirasın korunarak gelecek nesillere "
            "aktarılması büyük önem taşımaktadır. Günümüz mimarları da bu köklü gelenekten ilham alarak hem çevreye "
            "duyarlı hem de modern yaşamın ihtiyaçlarına cevap veren özgün yapılar tasarlamaya devam etmektedir."
        ),
    },
    {
        "id": "tarim_anadolu",
        "title": "Anadolu'da Tarım ve Toprak",
        "text": (
            "Dört mevsimin belirgin biçimde yaşandığı Anadolu coğrafyası, binlerce yıldır tarımsal üretimin en verimli "
            "merkezlerinden biri olmuştur. Karadeniz'in çay ve fındık bahçelerinden Ege'nin zeytinliklerine, İç "
            "Anadolu'nun uçsuz bucaksız buğday tarlalarından Akdeniz'in narenciye ovalarına kadar her bölge kendine "
            "özgü ürünler yetiştirir. Günümüzde modern sulama teknikleri, toprak analizleri ve akıllı tarım uygulamaları "
            "sayesinde hem ürün kalitesi artmakta hem de su kaynakları daha tasarruflu kullanılmaktadır. Yerel tohumların "
            "korunması ve çiftçilerin bilimsel yöntemlerle desteklenmesi, gıda güvencesinin en sağlam teminatıdır. "
            "Toprağın verimini koruyarak sürdürülebilir üretim yapmak, kırsal kalkınmayı hızlandırır ve gelecek "
            "nesiller için sağlıklı besin kaynaklarının devamlılığını güvence altına alır."
        ),
    },
    {
        "id": "muzik_ritim",
        "title": "Müzik, Ritim ve Parmak Koordinasyonu",
        "text": (
            "Müzik aleti çalmak ile on parmak klavye kullanmak arasında şaşırtıcı derecede güçlü bir benzerlik vardır. "
            "Her iki beceride de parmakların bağımsız hareket edebilmesi, el-beyin koordinasyonu ve düzenli ritim duygusu "
            "belirleyici rol oynar. Başlangıçta yavaş ve hatasız çalınan bir melodi zamanla nasıl hızlanıp akıcı hale "
            "geliyorsa, F klavyede de önce doğruluğu oturtmak hızın kendiliğinden artmasını sağlar. Panik yapmadan, "
            "eşit aralıklarla ve sabit bir tempoda tuşlara basmak kas hafızasını en hızlı biçimde geliştirir. "
            "Her doğru vuruş bir sonraki hareketin zeminini hazırlar ve yazım sürecini zahmetsiz bir ritme dönüştürür. "
            "Günde on beş dakikalık odaklanmış pratik bile birkaç hafta içinde parmakların tuşlarla kurduğu uyumu "
            "gözle görülür biçimde güçlendirir ve yazım hatalarını belirgin ölçüde azaltır."
        ),
    },
    {
        "id": "hukuk_adalet",
        "title": "Hukuk Devleti ve Adalet Kavramı",
        "text": (
            "Hukuk devleti ilkesi, toplum düzeninin temel güvencesi ve bireysel hakların en sağlam koruyucusudur. "
            "Yasaların herkes için eşit biçimde uygulanması, yargı bağımsızlığı ve adil yargılanma hakkı çağdaş "
            "demokrasilerin vazgeçilmez unsurlarıdır. Adalet teşkilatının etkin ve hızlı işlemesinde hakim ve savcılar "
            "kadar, duruşma tutanaklarını ve resmi yazışmaları eksiksiz biçimde kayda geçiren zabıt katiplerinin de "
            "büyük emeği vardır. Söylenen her sözü doğru, hızlı ve imla kurallarına uygun şekilde yazıya dökmek "
            "yargılama sürecinin sağlıklı ilerlemesine doğrudan katkı sağlar. Bu nedenle mesleki titizlik ve sürekli "
            "gelişim her kamu görevlisi için temel bir sorumluluktur. Zamanında ve hatasız hazırlanan tutanaklar, "
            "hem vatandaşların adalete olan güvenini pekiştirir hem de kurumların iş yükünü düzenli biçimde azaltır."
        ),
    },
    {
        "id": "denizcilik_ulasim",
        "title": "Denizler ve Liman Kentleri",
        "text": (
            "Üç tarafı denizlerle çevrili ülkemizde denizcilik kültürü ve liman kentleri tarih boyunca ekonomik ve "
            "sosyal yaşamın merkezinde yer almıştır. Ticaret gemilerinin yanaştığı büyük limanlar, şehirlerin dış "
            "dünyayla kurduğu en önemli köprülerdir. Sabahın erken saatlerinde denize açılan balıkçı tekneleri, "
            "kıyıdaki hareketliliğin ilk işaretidir. Deniz taşımacılığı hem yüksek yük kapasitesi hem de düşük enerji "
            "tüketimi sayesinde küresel ticaretin bel kemiğini oluşturur. Denizlerimizin temiz tutulması, kıyı "
            "ekosistemlerinin korunması ve denizcilik eğitiminin güçlendirilmesi gelecek açısından büyük fırsatlar "
            "sunmaktadır. Modern tersaneler ve çevre dostu gemi tasarımları, bu köklü sektörün sürdürülebilir "
            "biçimde büyümesine, küresel rekabet gücünün artmasına ve yeni istihdam alanlarının oluşmasına doğrudan öncülük etmektedir."
        ),
    },
    {
        "id": "siber_guvenlik",
        "title": "Dijital Dünyada Veri Güvenliği",
        "text": (
            "Bilgi teknolojilerinin hayatın her alanına yayılmasıyla birlikte kişisel verilerin ve kurumsal sistemlerin "
            "korunması kritik bir öncelik haline gelmiştir. Güçlü parolalar kullanmak, yazılımları düzenli olarak "
            "güncellemek ve kaynağı belirsiz bağlantılara karşı dikkatli olmak temel güvenlik alışkanlıkları arasındadır. "
            "Açık kaynaklı işletim sistemleri, kodlarının herkes tarafından denetlenebilmesi sayesinde güvenlik "
            "açıklarının hızla tespit edilip kapatılmasına olanak tanır. Kurumlarda yürütülen farkındalık eğitimleri, "
            "teknik önlemler kadar önemlidir; çünkü güvenliğin en güçlü halkası bilinçli ve dikkatli kullanıcılardır. "
            "Düzenli yedekleme alışkanlığı ve çok aşamalı kimlik doğrulama yöntemleri, olası veri kayıplarını "
            "önlemede ve kurumsal sistem bütünlüğünü korumada hayati bir koruma kalkanı oluşturur."
        ),
    },
    {
        "id": "spor_disiplin",
        "title": "Spor ve Zihinsel Dayanıklılık",
        "text": (
            "Düzenli spor yapmak yalnızca bedensel sağlığı güçlendirmekle kalmaz, aynı zamanda zihinsel odaklanma "
            "ve stres yönetimi becerilerini de geliştirir. Uzun mesafe koşucuları nasıl nefeslerini ve adımlarını "
            "yarış boyunca dengeli biçimde ayarlarsa, sınavlara veya yoğun projelere hazırlanan bireyler de enerjilerini "
            "doğru yönetmeyi öğrenmelidir. Başarı tek seferlik büyük bir çabadan ziyade, her gün aksatmadan yapılan "
            "küçük antrenmanların birikimidir. Zorluklar karşısında pes etmeden devam edebilme gücü, hem spor "
            "sahalarında hem de mesleki yaşamda fark yaratan en önemli özelliktir. Her gün bir önceki günden biraz "
            "daha iyi olmaya odaklanan bireyler, zamanla hem fiziksel hem de zihinsel kapasitelerinin sınırlarını "
            "sağlıklı biçimde genişleterek mesleki ve kişisel yaşamlarında kalıcı başarılara imza atarlar."
        ),
    },
    {
        "id": "kutuphane_arsiv",
        "title": "Kütüphaneler ve Bilgi Hafızası",
        "text": (
            "Kütüphaneler, insanlığın yüzyıllar boyunca biriktirdiği bilgiyi, sanatı ve düşünce mirasını koruyan "
            "sessiz hazinelerdir. Eski el yazmalarından modern dijital arşivlere uzanan geniş koleksiyonlar, araştırmacılara "
            "ve öğrencilere sınırsız bir öğrenme ortamı sunar. Günümüzde elektronik katalog sistemleri sayesinde aranan "
            "bir kaynağa saniyeler içinde ulaşılabilmekte, nadir eserler dijital ortama aktarılarak yıpranmadan "
            "korunabilmektedir. Sessiz okuma salonlarında çalışmak, odaklanma gücünü artırarak derinlemesine öğrenmeyi "
            "teşvik eder. Bilgiye erişimin ücretsiz ve eşit olması, gelişen bir toplumun en güçlü göstergelerinden biridir. "
            "Her yeni okuyucuyla birlikte kütüphaneler yalnızca kitapların saklandığı binalar değil, fikirlerin "
            "filizlendiği ve toplumsal belleğin tazelendiği canlı kültür merkezleri haline dönüşür."
        ),
    },
    {
        "id": "gastronomi_mutfak",
        "title": "Anadolu Mutfağının Zenginliği",
        "text": (
            "Anadolu mutfağı, binlerce yıllık kültürel etkileşimin ve zengin yerel ürün çeşitliliğinin bir araya "
            "gelmesiyle şekillenmiş köklü bir gastronomi geleneğidir. Zeytinyağlı yemeklerden taş fırında pişen "
            "ekmeklere, yöresel çorbalardan özenle hazırlanan tatlılara kadar her tarif bulunduğu bölgenin iklimini "
            "ve yaşam biçimini yansıtır. Mevsiminde yetişen taze sebzeler, doğal baharatlar ve sabırla uygulanan "
            "pişirme yöntemleri yemeklere benzersiz bir lezzet katar. Aynı sofra etrafında buluşmak, paylaşma ve "
            "misafirperverlik kültürümüzün en sıcak geleneklerinden biri olarak nesilden nesile aktarılmaktadır. "
            "Coğrafi işaretli ürünlerin korunması ve geleneksel tariflerin kayıt altına alınması, bu değerli mutfak "
            "mirasının gelecekte de tüm özgünlüğünü ve zenginliğini koruyarak sağlıklı biçimde yaşamasını sağlamaktadır."
        ),
    },
]


_DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@lru_cache(maxsize=1)
def load_adalet_texts() -> Dict[str, Dict[str, List[Dict[str, str]]]]:
    """Adalet Bakanlığı resmi uygulama sınavı metinlerini (zabıt, icra, cte) yükler."""
    json_path = _DATA_DIR / "adalet_metinleri.json"
    if not json_path.exists():
        return {"zabit": {}, "icra": {}, "cte": {}}
    with json_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _build_zabit_texts() -> List[Dict[str, str]]:
    data = load_adalet_texts()
    zabit_by_year = data.get("zabit", {})
    result: List[Dict[str, str]] = []
    for year in sorted(zabit_by_year.keys(), reverse=True):
        result.extend(zabit_by_year[year])
    return result


ZABIT_TEXTS: List[Dict[str, str]] = _build_zabit_texts()


# Zayıf tuş odaklı adaptif alıştırma için Türkçe kelime havuzu
_TR_WORD_BANK: List[str] = [
    "aile", "akıl", "alan", "altın", "amaç", "anlam", "araç", "arkadaş", "aslan", "aşama",
    "bağ", "bakım", "balık", "barış", "başarı", "bayrak", "bebek", "belge", "benzer", "beyaz",
    "bilgi", "bilim", "birey", "birlik", "bitki", "bolluk", "boşluk", "böcek", "bölge", "büyük",
    "cam", "canlı", "cevap", "cesur", "cihaz", "cümle", "çaba", "çağrı", "çalışma", "çanta",
    "çekirdek", "çeşit", "çevre", "çizgi", "çocuk", "çözüm", "dağ", "dakika", "dalga", "damla",
    "davet", "değer", "değişim", "denge", "deniz", "derece", "ders", "destek", "devam", "devlet",
    "dilek", "dinamik", "dirlik", "doğa", "doğru", "doktor", "dolu", "dost", "dönem", "düğüm",
    "dünya", "düzen", "düşünce", "edebiyat", "eğitim", "ekip", "ekmek", "ekran", "elma", "emek",
    "enerji", "engel", "erdem", "erken", "eser", "etki", "evren", "eylem", "fark", "fayda",
    "fener", "fırsat", "fikir", "fırtına", "fizik", "formül", "fuar", "gece", "gelecek", "gelir",
    "gemi", "genç", "geniş", "gerçek", "gerek", "giriş", "gitar", "gizem", "gölge", "gönül",
    "görev", "görüş", "gözlem", "güç", "gül", "gümüş", "gün", "güneş", "güven", "güzel",
    "haber", "hafif", "hak", "halk", "hamle", "harf", "harita", "hasta", "hatıra", "hava",
    "hayat", "hazır", "hedef", "hekim", "hesap", "hız", "hikaye", "hukuk", "huzur", "hücre",
    "ışık", "ırmak", "ısı", "iğne", "iklim", "ilke", "ilgi", "imza", "inanç", "insan",
    "işaret", "işlem", "iyi", "iz", "izin", "jandarma", "jel", "jeton", "jüri", "kablo",
    "kader", "kadın", "kağıt", "kalem", "kalite", "kalp", "kamu", "kanun", "kapı", "karar",
    "kardeş", "kavram", "kaynak", "kazanç", "kedi", "kelime", "kemik", "kenar", "kent", "kesin",
    "kılavuz", "kır", "kısa", "kış", "kıyı", "kız", "kitap", "klavye", "kod", "koku",
    "kolay", "konu", "koşul", "kral", "kural", "kurum", "kuş", "kutu", "kuvvet", "kültür",
    "küme", "küçük", "lale", "lamba", "liman", "liste", "lokma", "madde", "makale", "makine",
    "mavi", "mekan", "mektup", "merkez", "mesafe", "meslek", "metin", "mevsim", "meydan", "millet",
    "mimar", "miras", "misafir", "model", "modern", "mutlu", "müdür", "müzik", "nakış", "nasıl",
    "neden", "nefes", "nehir", "nesil", "net", "neşe", "niyet", "nokta", "not", "nöbet",
    "numara", "nüfus", "ocak", "odak", "okul", "okur", "olay", "olgu", "olumlu", "omuz",
    "onur", "oran", "ordu", "orman", "ortak", "ortam", "otobüs", "oyun", "ozan", "öbek",
    "ödül", "öğle", "öğrenci", "öğretmen", "ölçü", "ömür", "önem", "öneri", "örnek", "örtü",
    "öykü", "öz", "özel", "özgür", "özlem", "paket", "pamuk", "pano", "para", "parça",
    "pardus", "park", "parmak", "pay", "pazar", "pencere", "perde", "plan", "puan", "pusula",
    "radyo", "rahat", "rakam", "rapor", "rehber", "renk", "resim", "resmi", "ritim", "roman",
    "ruh", "rüzgar", "saat", "sabah", "sabır", "sağlık", "sahne", "salı", "sanat", "saniye",
    "sayfa", "saygı", "sayı", "sebep", "seçim", "seçkin", "sedir", "sefer", "selam", "sembol",
    "senet", "sergi", "serin", "serüven", "ses", "sevgi", "sevinç", "seyir", "sıcak", "sınıf",
    "sınır", "sıra", "silgi", "simge", "sistem", "soğuk", "sokak", "soluk", "sonuç", "soru",
    "sorun", "sosyal", "soylu", "söz", "sözcük", "sözlük", "su", "sunum", "süre", "süreç",
    "süt", "şafak", "şair", "şaka", "şans", "şarkı", "şart", "şehir", "şekil", "şemsiye",
    "şifreli", "şiir", "şimdi", "şoför", "şube", "şükür", "şüphe", "tablo", "tahmin", "takım",
    "taklit", "talep", "tam", "tanık", "tanım", "taraf", "tarım", "tarih", "tasarım", "taş",
    "tatil", "tavan", "tebrik", "tecrübe", "tedbir", "teklif", "teknik", "temel", "temiz", "tempo",
    "tepe", "tercih", "terim", "teslim", "test", "teşekkür", "ticaret", "tohum", "toplum", "toprak",
    "tören", "trafik", "turizm", "tutanak", "tuş", "tüm", "tür", "türkçe", "tüzük", "uçak",
    "ufuk", "uğur", "ulaşım", "ulus", "umut", "unsur", "uygar", "uygulama", "uyku", "uyum",
    "uzak", "uzman", "uzun", "ücret", "üçgen", "ülke", "ümit", "ünlü", "üretim", "ürün",
    "üst", "ütü", "üye", "üzüm", "vakit", "varlık", "vatan", "vazife", "veri", "verim",
    "vesika", "vicdan", "vize", "vuruş", "yağmur", "yakın", "yalnız", "yamaç", "yanıt", "yapı",
    "yaprak", "yarar", "yardım", "yarın", "yarış", "yasak", "yaşam", "yatırım", "yavaş", "yayla",
    "yazar", "yazı", "yazılım", "yedek", "yeşil", "yeter", "yetki", "yıldız", "yıl", "yiğit",
    "yoğun", "yol", "yorum", "yön", "yöntem", "yudum", "yulaf", "yumuşak", "yurt", "yuva",
    "yük", "yüksek", "yürek", "yüz", "yüzük", "zaman", "zarf", "zayıf", "zeki", "zemin",
    "zengin", "zeytin", "zihin", "zincir", "zirve", "ziyaret", "zor", "zorunlu",
]


def generate_adaptive_drill(weak_keys: Sequence[str], length: int = 380) -> str:
    """Kullanıcının zayıf/yavaş tuşlarını hedefleyen Türkçe kelime alıştırması üretir."""
    targets = [k for k in weak_keys if k and not k.isspace()]
    if not targets:
        targets = ["ğ", "ş", "ü", "ö", "ç", "ı"]

    target_set = set(targets)
    scored_words: List[tuple[int, str]] = []
    for word in _TR_WORD_BANK:
        score = sum(1 for ch in word if ch in target_set)
        if score > 0:
            scored_words.append((score, word))

    if not scored_words:
        pool = list(_TR_WORD_BANK)
    else:
        scored_words.sort(key=lambda item: item[0], reverse=True)
        top_n = max(20, len(scored_words) // 2)
        pool = [w for _, w in scored_words[:top_n]]

    rng = random.Random()
    pieces: List[str] = []
    current_len = 0
    last_word = ""
    while current_len < length:
        word = rng.choice(pool)
        if word == last_word and len(pool) > 1:
            continue
        last_word = word
        pieces.append(word)
        current_len += len(word) + 1

    return " ".join(pieces)


SYLLABLE_DRILLS: List[Dict[str, str]] = [
    {
        "id": "syl_ikili",
        "title": "Sık İkili Harfler (ar, en, an, er, in, la)",
        "description": "Türkçede en sık tekrarlanan harf çiftlerini refleks haline getirin.",
        "text": (
            "ar er an en in la le ka ke ma me ta te da de ra re ya ye sa se "
            "karar veren insan erken gelir alan derin kararlı erdemli yarınlar "
            "anlamlı kelimeler sıralanır kalemler defterler masalar sandalyeler "
            "karar veren insan erken gelir alan derin kararlı erdemli yarınlar "
            "anlamlı kelimeler sıralanır zamanla parmaklar bu ikili geçişleri "
            "hiç düşünmeden aynı ritimde yazar"
        ),
    },
    {
        "id": "syl_ekler",
        "title": "Türkçe Yapım ve Çekim Ekleri (-lar, -ler, -lık, -yor)",
        "description": "Türkçenin sondan eklemeli yapısındaki ekleri tek hamlede yazın.",
        "text": (
            "çalışmalarımız değerlendiriliyor hazırlıklarımız tamamlanıyor "
            "öğrencilerimiz kitaplıklardan yararlanıyorlar görevliler belgeleri "
            "dosyalıyorlar yönetmelikler güncellenmektedir başvurular dikkatle "
            "incelenmektedir kararlılığımız sürüyor verimliliğimiz artıyor "
            "düzenlilik başarının anahtarıdır çalışmalarımız değerlendiriliyor "
            "hazırlıklarımız tamamlanıyor ve sonuçlar paylaşılıyor"
        ),
    },
    {
        "id": "syl_sesli_sessiz",
        "title": "Sesli–Sessiz Akışı (Sol–Sağ El Dengesi)",
        "description": "F klavyenin sol el sesli, sağ el sessiz dağılımıyla yüksek tempo yakalayın.",
        "text": (
            "al el il ol ul öl ül ak ek ik ok uk ök ük at et it ot ut öt üt "
            "kala kele kili kolo kulu kümü tüle tale tilo tola tulu kalem "
            "kilim kulak kelam kitap kalıp kural karar kanun kademe kaide "
            "akıl emek ilim onay umut özen ümit kalem kilim kulak kelam "
            "kitap kalıp kural karar kanun düzenli ritimle akıcı yazım"
        ),
    },
    {
        "id": "syl_ozel_harfler",
        "title": "Türkçe Özel Harfler (ğ, ş, ç, ö, ü, ı)",
        "description": "Türkçeye özgü altı harfi içeren yoğun kelimelerle hata oranını sıfırlayın.",
        "text": (
            "yağmur güneş çiçek öğle ümit ışık çağrı şafak çizgi öykü ürün ılık "
            "bağış şekil çabuk ölçü ünvan ırmak dağlık şükür çeşme ödül üslup "
            "ısı ağaç şenlik çözüm örgü üçgen ılıman yağış şerit çalışma "
            "öğrenci üzüm ızgara çağdaş şöhret çetin özenli üretken ışıklı "
            "yağmur güneş çiçek öğle ümit ışık çağrı şafak çizgi öykü ürün ılık"
        ),
    },
    {
        "id": "syl_resmi_kaliplar",
        "title": "Resmi Yazışma ve Hukuk Kalıpları",
        "description": "Zabıt katipliği ve devlet yazışmalarında sık geçen kalıp ifadeler.",
        "text": (
            "gereği düşünüldü karar verildi arz ederim bilgilerinize sunulur "
            "gereğini rica ederim dosya incelendi duruşmaya devam olundu "
            "taraf vekillerinin beyanları tutanağa geçirildi tebligat kanunu "
            "hükümleri uyarınca işlem yapılmasına oy birliği ile karar verildi "
            "işbu tutanak okunarak imza altına alındı gereği düşünüldü "
            "karar verildi bilgilerinize sunulur gereğini rica ederim"
        ),
    },
    {
        "id": "syl_capraz_ritim",
        "title": "Sağ–Sol El Çapraz Ritim Antrenmanı",
        "description": "Her tuşta el değiştiren kelimelerle maksimum vuruş hızına ulaşın.",
        "text": (
            "elma kale masa kasa yasa lale dere tepe kese neşe gece hece "
            "fener kemer sepet demet melek felek çekiç beşik eşik aşık "
            "elma kale masa kasa yasa lale dere tepe kese neşe gece hece "
            "fener kemer sepet demet melek felek çekiç beşik eşik aşık "
            "parmaklar iki el arasında dengeli biçimde gidip geldikçe hız artar"
        ),
    },
]
