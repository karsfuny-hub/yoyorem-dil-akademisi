import io
import json
import os
import tempfile
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import errors, types
from gtts import gTTS


st.set_page_config(page_title="Yoyorem Dil Akademisi", page_icon="🎓")
KAYIT_DOSYASI = "ogrenci_kayit.json"
YEREL_KAYIT = False  # Eski JSON kayıtlarını kullanmak için yalnızca kendi bilgisayarında True yap.
MODEL_LISTESI = ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]


def kayit_yukle():
    if not YEREL_KAYIT:
        return st.session_state.get("oturum_kayitlari", {})
    try:
        with open(KAYIT_DOSYASI, "r", encoding="utf-8") as f:
            veri = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        st.error(f"`{KAYIT_DOSYASI}` okunamadı. Dosyayı yedekleyip kontrol et.")
        st.stop()
    if not isinstance(veri, dict):
        st.error(f"`{KAYIT_DOSYASI}` beklenen kayıt biçiminde değil.")
        st.stop()
    return veri


def kayit_sakla(veri):
    if not YEREL_KAYIT:
        st.session_state.oturum_kayitlari = veri
        return
    gecici_dosya = None
    dizin = os.path.dirname(os.path.abspath(KAYIT_DOSYASI))
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=dizin, delete=False
        ) as f:
            gecici_dosya = f.name
            json.dump(veri, f, ensure_ascii=False, indent=2)
        os.replace(gecici_dosya, KAYIT_DOSYASI)
        gecici_dosya = None
    finally:
        if gecici_dosya is not None:
            try:
                os.remove(gecici_dosya)
            except OSError:
                pass


def guvenli_gemini(api_key, icerik):
    son_hata = "Kullanılabilir model bulunamadı. MODEL_LISTESI'ni kontrol et."
    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=35_000),
        )
    except Exception:
        return "", "Gemini istemcisi başlatılamadı. API anahtarını ve paket kurulumunu kontrol et."
    for model in MODEL_LISTESI:
        try:
            yanit = client.models.generate_content(model=model, contents=icerik)
            metin = (yanit.text or "").strip()
        except errors.APIError as hata:
            kod = hata.code
            if kod == 404:
                continue
            if kod in (500, 502, 503, 504):
                son_hata = "Gemini şu anda yanıt veremiyor. Daha sonra tekrar dene."
                continue
            mesajlar = {
                400: "Gemini isteği kabul etmedi. API anahtarını ve modelin ses desteğini kontrol et.",
                401: "Gemini API anahtarı doğrulanamadı.",
                403: "Bu API anahtarının isteğe erişim izni yok.",
                429: "Gemini kullanım kotasına veya istek sınırına ulaşıldı.",
            }
            return "", mesajlar.get(kod, f"Gemini isteği başarısız oldu (kod: {kod}).")
        except Exception:
            son_hata = "Gemini isteği tamamlanamadı. Bağlantını kontrol et."
            continue
        if metin:
            return metin, ""
        son_hata = "Gemini boş yanıt döndürdü. Lütfen tekrar dene."
    return "", son_hata


kayitlar = kayit_yukle()
s = st.session_state
TELAFFUZ_MODU = "🎯 Akıcı Telaffuz Koçu"
SOHBET_MODU = "🗣️ Canlı Karşılıklı Sohbet"
GENEL_ALAN = "🌍 Genel Hayat & Sosyal Sohbet"
OGRETMEN = "Öğretmen"
SEVIYE_SIRASI = ("A1", "A2", "B1", "B2", "C1")
DERS_SAYISI = 20
TELAFFUZ_SON_DERS = 10

for k, v in [
    ("adim", "giris"),
    ("isim", ""),
    ("dil", "🇩🇪 Almanca"),
    ("seviye", "A1"),
    ("ders", 1),
    ("mod", TELAFFUZ_MODU),
    ("alan", GENEL_ALAN),
    ("konu", "☕ Günlük Hayat & Sosyal Sohbet"),
    ("yorum", ""),
    ("tr_ses", ""),
    ("hedef_ses", ""),
    ("sayac", 0),
    ("diyalog", []),
    ("sohbet_yorum", ""),
    ("tekrar_cumlesi", ""),
    ("hata", ""),
]:
    if k not in s:
        s[k] = v

api_key = st.sidebar.text_input("🔑 Gemini API Anahtarı:", type="password").strip()
st.sidebar.caption("gTTS ile seslendirilen metin Google’a gönderilir.")

KONULAR = [
    "☕ Günlük Hayat & Sosyal Sohbet",
    "💼 İş Dünyası & Kariyer",
    "✈️ Seyahat & Kültür",
    "🍽️ Restoran & Alışveriş",
    "🎯 Serbest Konuşma (Her Konuda)",
]
ALANLAR = [
    GENEL_ALAN,
    "💊 Eczane & Sağlık Danışmanlığı",
    "🏨 Turizm & Otelcilik",
    "💼 İş Dünyası & Ticaret",
]

DIL_VERI = {
    "🇩🇪 Almanca": {
        "kod": "de-DE", "ad": "Almanca",
        "test": ("Könnten Sie mir bitte sagen, wie spät es ist und wo der Bahnhof liegt?", "Bana saatin kaç olduğunu ve tren istasyonunun nerede olduğunu söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Hallo, ich heiße {isim}.", "Merhaba, benim adım {isim}."),
                ("Ich wohne in der Türkei.", "Türkiye'de yaşıyorum."),
                ("Wie geht es Ihnen heute?", "Bugün nasılsınız?"),
                ("Ich möchte bitte ein Glas Wasser.", "Bir bardak su rica ediyorum."),
            ],
            "A2": [
                ("Könnten Sie das bitte etwas langsamer wiederholen?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Entschuldigung, wie komme ich zum Zentrum?", "Affedersiniz, merkeze nasıl gidebilirim?"),
                ("Ich möchte gerne einen Kaffee bestellen.", "Bir kahve sipariş etmek istiyorum."),
                ("Können Sie mir ein gutes Restaurant empfehlen?", "Bana iyi bir restoran tavsiye edebilir misiniz?"),
            ],
            "B1": [
                ("Meiner Meinung nach ist das eine ausgezeichnete Idee.", "Bence bu mükemmel bir fikir."),
                ("Ich arbeite derzeit an einem sehr interessanten Projekt.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Könnten wir das Thema morgen genauer besprechen?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Vielen Dank für Ihre Zeit und das angenehme Gespräch.", "Vaktiniz ve bu güzel sohbet için çok teşekkür ederim."),
            ],
        },
        "giris": ("Hallo! Schön, dass du da bist. Wie läuft dein Tag heute so?", "Merhaba! Burada olman ne güzel. Bugün günün nasıl geçiyor?"),
    },
    "🇬🇧 İngilizce": {
        "kod": "en-US", "ad": "İngilizce",
        "test": ("Could you please tell me what time it is and how to get to the city center?", "Bana saatin kaç olduğunu ve şehir merkezine nasıl gideceğimi söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Hello, my name is {isim}.", "Merhaba, benim adım {isim}."),
                ("I live in Turkey.", "Türkiye'de yaşıyorum."),
                ("How are you doing today?", "Bugün nasılsın?"),
                ("I would like a glass of water, please.", "Lütfen bir bardak su istiyorum."),
            ],
            "A2": [
                ("Could you please repeat that a bit slower?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Excuse me, how can I get to the train station?", "Affedersiniz, tren istasyonuna nasıl gidebilirim?"),
                ("I would like to order a cup of coffee.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("Can you recommend a good local restaurant?", "İyi bir yerel restoran tavsiye edebilir misiniz?"),
            ],
            "B1": [
                ("From my perspective, this is the most effective solution.", "Benim bakış açıma göre bu en etkili çözüm."),
                ("I am currently working on improving my communication skills.", "Şu anda iletişim becerilerimi geliştirmek üzerinde çalışıyorum."),
                ("Could we discuss this topic in more detail tomorrow?", "Bu konuyu yarın daha detaylı tartışabilir miyiz?"),
                ("Thank you very much for your time and this great conversation.", "Zamanınız ve bu harika sohbet için çok teşekkür ederim."),
            ],
        },
        "giris": ("Hi there! Glad to see you. How is your day going so far?", "Selam! Seni gördüğüme sevindim. Bugün günün şu ana kadar nasıl gidiyor?"),
    },
    "🇷🇺 Rusça": {
        "kod": "ru-RU", "ad": "Rusça",
        "test": ("Не могли бы вы подсказать, который час и как пройти к центру города?", "Saatin kaç olduğunu ve şehir merkezine nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Привет, меня зовут {isim}.", "Merhaba, benim adım {isim}."),
                ("Я живу в Турции.", "Türkiye'de yaşıyorum."),
                ("Как у вас сегодня дела?", "Bugün nasılsınız?"),
                ("Принесите, пожалуйста, стакан воды.", "Lütfen bir bardak su getirin."),
            ],
            "A2": [
                ("Не могли бы вы повторить это немного медленнее?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Извините, как пройти к вокзалу?", "Affedersiniz, tren istasyonuna nasıl gidilir?"),
                ("Я хотел бы заказать чашку кофе.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("Не подскажете хороший ресторан поблизости?", "Yakınlarda iyi bir restoran önerebilir misiniz?"),
            ],
            "B1": [
                ("На мой взгляд, это отличное и правильное решение.", "Bence bu harika ve doğru bir karar."),
                ("Сейчас я работаю над одним очень интересным проектом.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Можем ли мы обсудить эту тему подробнее завтра?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Большое спасибо за ваше время и приятную беседу.", "Vaktiniz ve keyifli sohbetiniz için çok teşekkür ederim."),
            ],
        },
        "giris": ("Привет! Рад тебя видеть. Как проходит твой день?", "Merhaba! Seni gördüğüme sevindim. Günün nasıl geçiyor?"),
    },
    "🇫🇷 Fransızca": {
        "kod": "fr-FR", "ad": "Fransızca",
        "test": ("Pourriez-vous me dire quelle heure il est et comment aller au centre-ville ?", "Bana saatin kaç olduğunu ve şehir merkezine nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Bonjour, je m'appelle {isim}.", "Merhaba, benim adım {isim}."),
                ("J'habite en Turquie.", "Türkiye'de yaşıyorum."),
                ("Comment allez-vous aujourd'hui ?", "Bugün nasılsınız?"),
                ("Je voudrais un verre d'eau, s'il vous plaît.", "Lütfen bir bardak su istiyorum."),
            ],
            "A2": [
                ("Pourriez-vous répéter cela un peu plus lentement ?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Excusez-moi, comment aller à la gare ?", "Affedersiniz, tren istasyonuna nasıl gidilir?"),
                ("Je voudrais commander un café, s'il vous plaît.", "Lütfen bir kahve sipariş etmek istiyorum."),
                ("Pouvez-vous me recommander un bon restaurant ?", "Bana iyi bir restoran tavsiye edebilir misiniz?"),
            ],
            "B1": [
                ("À mon avis, c'est une excellente idée pour avancer.", "Bence ilerlemek için bu mükemmel bir fikir."),
                ("Je travaille actuellement sur un projet très intéressant.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Pourrions-nous discuter de ce sujet plus en détail demain ?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Merci beaucoup pour votre temps et cette agréable discussion.", "Vaktiniz ve bu güzel sohbet için çok teşekkür ederim."),
            ],
        },
        "giris": ("Bonjour ! Ravi de te voir. Comment se passe ta journée ?", "Merhaba! Seni gördüğüme sevindim. Günün nasıl geçiyor?"),
    },
    "🇵🇱 Lehçe": {
        "kod": "pl-PL", "ad": "Lehçe",
        "test": ("Czy mógłby Pan powiedzieć, która jest godzina i jak dojść do centrum?", "Saatin kaç olduğunu ve merkeze nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Dzień dobry, nazywam się {isim}.", "Merhaba, benim adım {isim}."),
                ("Mieszkam w Turcji.", "Türkiye'de yaşıyorum."),
                ("Jak się dzisiaj Pan miewa?", "Bugün nasılsınız?"),
                ("Poproszę szklankę wody.", "Bir bardak su rica ediyorum."),
            ],
            "A2": [
                ("Czy mógłby Pan powtórzyć to nieco wolniej?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Przepraszam, jak dojść na dworzec?", "Affedersiniz, istasyona nasıl gidilir?"),
                ("Chciałbym zamówić filiżankę kawy.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("Czy może Pan polecić dobrą restaurację?", "İyi bir restoran tavsiye edebilir misiniz?"),
            ],
            "B1": [
                ("Moim zdaniem to jest naprawdę doskonały pomysł.", "Bence bu gerçekten harika bir fikir."),
                ("Obecnie pracuję nad bardzo interesującym projektem.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Czy moglibyśmy omówić ten temat dokładniej jutro?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Bardzo dziękuję za poświęcony czas i miłą rozmowę.", "Ayırdığınız zaman ve güzel sohbet için çok teşekkür ederim."),
            ],
        },
        "giris": ("Cześć! Miło cię widzieć. Jak mija twój dzień?", "Selam! Seni gördüğüme sevindim. Günün nasıl geçiyor?"),
    },
}


def ses_cal(metin, kod, hiz=0.9):
    temiz = metin.replace("*", "").replace("#", "").replace("`", "").split("\n")[0].strip()
    if not temiz:
        return
    dil_kisa = kod.split("-")[0]
    try:
        ses_buf = io.BytesIO()
        gTTS(text=temiz, lang=dil_kisa, slow=(hiz < 0.7)).write_to_fp(ses_buf)
    except Exception:
        st.caption("🔈 Sesli okuma şu an yapılamadı. İnternet bağlantınızı kontrol edin.")
        return
    try:
        cihaz = st.context.headers.get("User-Agent", "").lower()
    except Exception:
        cihaz = ""
    iphone_mu = ("iphone" in cihaz) or ("ipad" in cihaz)
    st.audio(ses_buf.getvalue(), format="audio/mp3", autoplay=(not iphone_mu))


def tarayicidan_dinlet(metin, kod, dugmeler):
    veri = json.dumps(
        {"metin": metin, "kod": kod}, ensure_ascii=True
    ).replace("<", "\\u003c")
    dugme_html = "".join(
        f'<button type="button" onclick="oku({hiz})" style="background:{renk}">'
        f"{etiket}</button>"
        for etiket, hiz, renk in dugmeler
    )
    components.html(
        f"""
        <style>
            body {{ margin: 0; }}
            .dugmeler {{ display: flex; flex-wrap: wrap; gap: 8px; }}
            button {{
                color: #fff; border: 0; padding: 9px 16px;
                border-radius: 8px; cursor: pointer; font-weight: bold;
            }}
        </style>
        <div class="dugmeler">{dugme_html}</div>
        <script>
            const veri = {veri};
            function oku(hiz) {{
                if (!("speechSynthesis" in window)) return;
                window.speechSynthesis.cancel();
                const ses = new SpeechSynthesisUtterance(veri.metin);
                ses.lang = veri.kod;
                ses.rate = hiz;
                window.speechSynthesis.speak(ses);
            }}
        </script>
        """,
        height=84 if len(dugmeler) > 1 else 48,
    )


def ilerlemeyi_kaydet(seviye, ders, *, liste_kodu=None, liste=None):
    anahtar = f"{s.isim}_{s.dil}"
    eski_kayit = kayitlar.get(anahtar)
    kayit = dict(eski_kayit) if isinstance(eski_kayit, dict) else {}
    kayit.update(seviye=seviye, ders=ders, alan=s.alan)
    if liste_kodu is not None and liste is not None:
        listeler = kayit.get("ders_listeleri", {})
        if not isinstance(listeler, dict):
            listeler = {}
        kayit["ders_listeleri"] = {**listeler, liste_kodu: liste}
    try:
        kayit_sakla({**kayitlar, anahtar: kayit})
    except OSError:
        s.hata = "İlerleme kaydedilemedi. Uygulama klasörünün yazma iznini kontrol et."
        return False
    kayitlar[anahtar] = kayit
    s.seviye, s.ders = seviye, ders
    return True


def parca_al(metin, etiket):
    return metin.partition(etiket)[2].partition("|")[0].strip(" *<>`\t\r\n")


def ai_dersler_uret(api_key, ad, seviye, alan, adet=8):
    if adet <= 0:
        return []
    istek = (
        f"Sen uzman bir {ad} eğitmenisin. '{alan}' alanında, {seviye} seviyesinde {adet} adet gerçekçi cümle üret. "
        f"Format (tam olarak {adet} satır): CUMLE: <{ad} cümle> | TR: <Türkçe çeviri + [Kelimeler: k1=a1, k2=a2]>. "
        "Başka hiçbir açıklama, numara veya işaret ekleme."
    )
    yanit, hata = guvenli_gemini(api_key, istek)
    if hata:
        raise RuntimeError(hata)
    sonuc = []
    for satir in yanit.splitlines():
        if "CUMLE:" in satir and "TR:" in satir:
            c = satir.split("CUMLE:", 1)[1].split("|", 1)[0].strip(" *<>`")
            t = satir.split("TR:", 1)[1].strip(" *<>`")
            if c and t:
                sonuc.append((c, t))
    return sonuc


def kayitli_dersleri_al(liste_kodu):
    kayit = kayitlar.get(f"{s.isim}_{s.dil}", {})
    listeler = kayit.get("ders_listeleri", {}) if isinstance(kayit, dict) else {}
    liste = listeler.get(liste_kodu, []) if isinstance(listeler, dict) else []
    if not isinstance(liste, list):
        return []
    return [
        (cift[0], cift[1])
        for cift in liste
        if isinstance(cift, (list, tuple))
        and len(cift) == 2
        and all(isinstance(metin, str) and metin.strip() for metin in cift)
    ]


def durum_ayir(metin):
    bas, ayirac, govde = metin.lstrip(" *`\t\r\n").partition("]")
    if ayirac and bas.startswith("["):
        return bas[1:].strip().upper(), govde.lstrip(" *`|:\t\r\n")
    return "", metin


def sesli_yanit(etiket, anahtar, talimat, bekleme_mesaji):
    st.caption("Kaydı bitirdiğinde sesin değerlendirme için Gemini’ye gönderilir.")
    ses = st.audio_input(etiket, key=f"{anahtar}_{s.sayac}")
    if ses is None:
        return None
    # Başarısız isteklerde de eski kayıt tekrar gönderilmesin.
    s.sayac += 1
    ses_verisi = ses.getvalue()
    if not 5_000 <= len(ses_verisi) <= 2_000_000:
        s.hata = "Ses kaydı çok kısa veya çok uzun. Lütfen kısa ve net bir kayıt yap."
        st.rerun()
    with st.spinner(bekleme_mesaji):
        metin, hata = guvenli_gemini(
            api_key,
            [
                types.Part.from_bytes(data=ses_verisi, mime_type="audio/wav"),
                types.Part.from_text(text=talimat),
            ],
        )
    if hata:
        s.hata = hata
        st.rerun()
    return metin


def sohbeti_sifirla():
    s.diyalog = []
    s.sohbet_yorum = ""
    s.hedef_ses = ""
    s.tekrar_cumlesi = ""


if s.isim and s.adim == "egitim":
    st.sidebar.success(f"👤 **{s.isim}**\n\n🌐 {s.dil} | Seviye: **{s.seviye}**")
    s.mod = st.sidebar.radio(
        "🎯 Çalışma Modu:",
        [TELAFFUZ_MODU, SOHBET_MODU],
        index=1 if s.mod == SOHBET_MODU else 0,
    )
    yeni_alan = st.sidebar.selectbox(
        "📚 Uzmanlık / Meslek Alanı:",
        ALANLAR,
        index=ALANLAR.index(s.alan) if s.alan in ALANLAR else 0,
    )
    if yeni_alan != s.alan:
        s.alan = yeni_alan
        s.ders = 1
        s.yorum = ""
    if s.mod == SOHBET_MODU:
        yeni_konu = st.sidebar.selectbox(
            "📌 Sohbet Konusu:",
            KONULAR,
            index=KONULAR.index(s.konu) if s.konu in KONULAR else 0,
            key="konu_secimi",
        )
        if yeni_konu != s.konu:
            s.konu = yeni_konu
            s.sayac += 1
            sohbeti_sifirla()
    if st.sidebar.button("🔄 Çıkış / Dil Değiştir"):
        s.update(
            adim="giris",
            mod=TELAFFUZ_MODU,
            alan=GENEL_ALAN,
            konu=KONULAR[0],
            yorum="",
            tr_ses="",
            hata="",
            sayac=s.sayac + 1,
        )
        sohbeti_sifirla()
        st.rerun()

if s.hata:
    st.error(s.hata)
    s.hata = ""

if s.tr_ses:
    bildirim = s.tr_ses
    s.tr_ses = ""
    ses_cal(bildirim, "tr-TR", 0.95)

if s.adim == "giris":
    st.title("🎓 Yoyorem Dil Akademisi")
    isim_in = st.text_input("👤 Adınız nedir?", value=s.isim, placeholder="Örn: Remzi")
    diller = list(DIL_VERI)
    dil_in = st.selectbox(
        "🌐 Çalışmak istediğiniz dil:",
        diller,
        index=diller.index(s.dil) if s.dil in diller else 0,
    )

    if isim_in.strip():
        temiz_isim = isim_in.strip().capitalize()
        k = kayitlar.get(f"{temiz_isim}_{dil_in}")
        if isinstance(k, dict):
            seviye = k.get("seviye", "A1")
            if seviye not in SEVIYE_SIRASI:
                seviye = "A1"
            ders = k.get("ders", 1)
            if type(ders) is not int or ders < 1:
                ders = 1
            alan = k.get("alan", GENEL_ALAN)
            if alan not in ALANLAR:
                alan = GENEL_ALAN
            st.success(
                f"📂 **Kayıt bulundu!** {temiz_isim}, {dil_in} dilinde "
                f"**{seviye}** seviyesinde **Ders {ders}** aşamasında kalmışsın."
            )
            c1, c2 = st.columns(2)
            if c1.button("▶️ Kaldığım Yerden Devam Et", type="primary"):
                s.isim, s.dil = temiz_isim, dil_in
                s.seviye, s.ders, s.alan = seviye, ders, alan
                s.adim = "egitim"
                st.rerun()
            if c2.button("📝 Seviye Testini Yeniden Yap"):
                s.isim, s.dil, s.alan = temiz_isim, dil_in, alan
                s.tr_ses = f"Merhaba {temiz_isim}, seviye testini yeniden başlatıyoruz."
                s.adim = "test"
                s.sayac += 1
                st.rerun()
        elif st.button("📝 Seviye Testine Başla (Zorunlu İlk Adım)", type="primary"):
            s.isim, s.dil, s.alan = temiz_isim, dil_in, GENEL_ALAN
            s.tr_ses = (
                f"Hoş geldin {temiz_isim}! {DIL_VERI[dil_in]['ad']} başlangıç "
                "seviyeni tahmin edebilmem için ekrandaki cümleyi mikrofona oku."
            )
            s.adim = "test"
            s.sayac += 1
            st.rerun()

elif s.adim == "test":
    v = DIL_VERI[s.dil]
    isim, ad = s.isim, v["ad"]
    test_c, test_tr = v["test"]
    st.title(f"🎙️ {isim} — {ad} Seviye Tespit Sınavı")
    st.info(
        "Başlangıç seviyeni tahmin edebilmem için bu cümleyi oku:\n\n"
        f"### `{test_c}`\n\n🇹🇷 **Türkçe Anlamı:** *{test_tr}*"
    )
    if st.button("🔊 Test Cümlesini Dinle"):
        ses_cal(test_c, v["kod"], 0.85)
    if st.sidebar.button("⬅️ Girişe Dön"):
        s.adim = "giris"
        s.sayac += 1
        st.rerun()
    if api_key:
        talimat = (
            f"Sen {ad} telaffuz değerlendiricisisin. Hedef cümle: {test_c}\n"
            "Yanıtına tek bir etiketle başla: Akıcı ve anlaşılır okumada [B1], "
            "orta düzey okumada [A2], belirgin zorlanmada [A1]. "
            "Kayıt sessizse, gürültü nedeniyle anlaşılamıyorsa veya hedef cümleyi "
            "okumaya yönelik bir konuşma yoksa [YENIDEN] yaz. "
            "Aksan farklılığını tek başına hata sayma. Etiketten sonra Türkçe kısa "
            "bir gerekçe ver. Sonuç yalnızca başlangıç tahminidir."
        )
        metin = sesli_yanit(
            "🎤 Önce sesi dinle, bitince mikrofona bas ve cümleyi oku:",
            "test",
            talimat,
            "Seviyen analiz ediliyor...",
        )
        if metin is not None:
            seviye, aciklama = durum_ayir(metin)
            if seviye == "YENIDEN":
                s.hata = "Kayıt değerlendirilemedi. Lütfen test cümlesini yeniden oku."
            elif seviye not in SEVIYE_SIRASI[:3]:
                s.hata = "Geçerli bir seviye sonucu alınamadı. Lütfen tekrar dene."
            elif ilerlemeyi_kaydet(seviye, 1):
                s.yorum = f"📊 **Başlangıç seviyesi tahminin: {seviye}.** {aciklama}"
                s.adim = "egitim"
            st.rerun()
    else:
        st.warning("👈 Seviye testi için sol menüden Gemini API anahtarını gir.")

elif s.adim == "egitim":
    v = DIL_VERI[s.dil]
    ad, kod, isim = v["ad"], v["kod"], s.isim
    if s.seviye not in SEVIYE_SIRASI:
        s.seviye, s.ders = "A1", 1
    seviye = s.seviye
    alan = s.alan

    if s.mod == TELAFFUZ_MODU:
        liste_kodu = f"{seviye}|{alan}|{DERS_SAYISI}"
        hafiza_anahtari = f"ai_liste{DERS_SAYISI}_{isim}_{kod}_{liste_kodu}"
        uretildi = False
        liste = s.get(hafiza_anahtari) or kayitli_dersleri_al(liste_kodu)
        if not liste:
            if not api_key:
                st.warning("👈 Bu dersleri hazırlamak için sol menüden Gemini API anahtarını gir.")
                st.stop()
            temel = v["dersler"].get(seviye, []) if alan == GENEL_ALAN else []
            eksik = max(0, DERS_SAYISI - len(temel))
            try:
                with st.spinner(f"{alan} — {seviye} {DERS_SAYISI} aşamalı müfredat hazırlanıyor..."):
                    ek = ai_dersler_uret(api_key, ad, seviye, alan, adet=eksik) if eksik else []
            except RuntimeError as hata:
                st.error(str(hata))
                st.button("🔄 Tekrar Dene", key="ders_tekrar")
                st.stop()
            liste = (temel + ek)[:DERS_SAYISI]
            if not liste:
                st.error("Dersler hazırlanamadı. Sayfayı yenileyip tekrar dene.")
                st.stop()
            s[hafiza_anahtari] = liste
            uretildi = True

        if type(s.ders) is not int or not 1 <= s.ders <= len(liste):
            s.ders = 1
        if uretildi and not ilerlemeyi_kaydet(seviye, s.ders, liste_kodu=liste_kodu, liste=liste):
            st.warning(s.hata)
            s.hata = ""

        toplam = len(liste)
        ham_c, ham_tr = liste[s.ders - 1]
        cumle = ham_c.replace("{isim}", isim)
        anlam = ham_tr.replace("{isim}", isim)
        sadece_tr = anlam.split("[Kelimeler:")[0].strip()

        if s.ders <= TELAFFUZ_SON_DERS:
            st.title(f"🎯 {isim} — {ad} ({seviye}) Ders {s.ders}/{toplam}")
            st.caption(f"📖 1. Aşama: Telaffuz & Okuma Pratiği | Alan: **{alan}**")
            st.info(f"### `{cumle}`\n\n🇹🇷 **Türkçe Anlamı:** *{anlam}*")
            tarayicidan_dinlet(
                cumle,
                kod,
                (
                    ("🔊 Doğal Hızda Dinle", 0.9, "#1565c0"),
                    ("🐢 Yavaş Dinle", 0.6, "#00897b"),
                ),
            )
        elif s.ders < toplam:
            st.title(f"🧠 {isim} — {ad} ({seviye}) Ders {s.ders}/{toplam}")
            st.caption(f"🧠 2. Aşama: Ezbersiz Sözlü Çeviri Sınavı | Alan: **{alan}**")
            st.warning(
                f"Aşağıdaki Türkçe cümleyi **ekranda metin görmeden {ad} diline çevirip** mikrofona söyle:\n\n"
                f"### 🇹🇷 \"{sadece_tr}\""
            )
        else:
            st.title(f"🏆 {isim} — {ad} ({seviye}) Kur Bitirme Finali ({s.ders}/{toplam})")
            st.caption(f"🏆 3. Aşama: KUR BİTİRME FİNAL SINAVI | Alan: **{alan}**")
            st.error(
                f"**Üst Kura Geçiş Sınavı:** Bu cümleyi hem doğru gramerle **{ad}** diline çevir "
                f"hem de akıcı bir aksanla söyle:\n\n### 🇹🇷 \"{sadece_tr}\""
            )

        if s.yorum:
            st.markdown(s.yorum)

        if api_key:
            if s.ders <= TELAFFUZ_SON_DERS:
                talimat = (
                    f"Sen çok dikkatli bir {ad} telaffuz öğretmenisin. Hedef cümle: {cumle}\n"
                    "Yanıtına tek bir etiketle başla: Tüm kelimeler doğru ve akıcı okunduysa [GECTI], "
                    "tek bir kelime veya ses hatası varsa [GECEMEZ], kayıt sessiz veya anlaşılmazsa [YENIDEN] yaz. "
                    "Yalnızca aksan farklılığını hata sayma. "
                    "Etiketten sonra şu biçimi kullan: SES: Türkçe tek cümle sesli geri bildirim | EKRAN: Türkçe detaylı düzeltme veya övgü."
                )
            elif s.ders < toplam:
                talimat = (
                    f"Sen {ad} sözlü çeviri sınavı uzmanısın. Öğrenciye verilen Türkçe cümle: '{sadece_tr}'. "
                    f"Beklenen doğru {ad} çevirisi: '{cumle}'. Öğrenci yabancı metni görmeden çeviriyi sesli söyledi. "
                    "Yanıtına tek bir etiketle başla: Anlam ve gramer bu seviyeye uygunsa [GECTI], yanlış veya eksikse [GECEMEZ], kayıt anlaşılmazsa [YENIDEN] yaz. "
                    "Etiketten sonra şu biçimi kullan: SES: Türkçe tek cümle sesli geri bildirim | EKRAN: Türkçe değerlendirme ve doğru çeviri."
                )
            else:
                talimat = (
                    f"Sen tavizsiz bir {ad} kur bitirme final jürisisin. Öğrenciye verilen Türkçe cümle: '{sadece_tr}'. "
                    f"Beklenen çeviri: '{cumle}'. Öğrenci çeviriyi sesli söyledi. "
                    "Yanıtına tek bir etiketle başla: Gramer, akıcılık ve telaffuz kusursuzsa [GECTI], en ufak eksikte [GECEMEZ], kayıt anlaşılmazsa [YENIDEN] yaz. "
                    "Etiketten sonra şu biçimi kullan: SES: Türkçe tek cümle sonuç | EKRAN: 100 üzerinden jüri puanı ve Türkçe detaylı değerlendirme."
                )
            metin = sesli_yanit(
                "🎤 Mikrofona bas ve cevabını sesli söyle:",
                "mic",
                talimat,
                "Cevabın değerlendiriliyor...",
            )
            if metin is not None:
                durum, govde = durum_ayir(metin)
                if durum not in ("GECTI", "GECEMEZ", "YENIDEN"):
                    s.hata = "Geçerli bir sonuç alınamadı. Lütfen tekrar dene."
                    st.rerun()
                s.tr_ses = parca_al(govde, "SES:")
                ekran = parca_al(govde, "EKRAN:") or govde
                if durum == "GECTI":
                    yeni_seviye, yeni_ders = seviye, s.ders + 1
                    if yeni_ders <= toplam:
                        baslik = f"✅ **Başarılı! Ders {yeni_ders}/{toplam} açıldı.**"
                    else:
                        yeni_ders = 1
                        idx = SEVIYE_SIRASI.index(seviye)
                        if idx + 1 < len(SEVIYE_SIRASI):
                            yeni_seviye = SEVIYE_SIRASI[idx + 1]
                            baslik = (
                                f"🏆 **{seviye} Kur Bitirme Sınavını geçtin! "
                                f"{yeni_seviye} Ders 1 açıldı.**"
                            )
                        else:
                            baslik = "👑 **C1 müfredatını tamamladın! İstersen baştan tekrar edebilirsin.**"
                    if ilerlemeyi_kaydet(yeni_seviye, yeni_ders):
                        s.yorum = f"{baslik}\n\n{ekran}".strip()
                elif durum == "YENIDEN":
                    s.yorum = "🔁 **Kayıt değerlendirilemedi. Lütfen yeniden kaydet.**"
                else:
                    s.yorum = f"⛔ **Cümleyi tekrar dene:**\n\n{ekran}"
                st.rerun()
        else:
            st.warning("👈 Mikrofonu kullanmak için sol menüden Gemini API anahtarını gir.")

    else:
        st.title(f"👨‍🏫 {isim} — Birebir {ad} Konuşma & Aksan Öğretmeni")
        st.caption(f"Seviye: **{seviye}** | Alan: **{alan}** | Konu: **{s.konu}**")
        if not s.diyalog:
            g_yabanci, g_tr = v["giris"]
            s.diyalog.append(
                {
                    "rol": OGRETMEN,
                    "metin": f"{g_yabanci}\n\n🇹🇷 ({g_tr})",
                    "ses": g_yabanci,
                }
            )
            s.hedef_ses = g_yabanci
            s.tekrar_cumlesi = ""
            s.sohbet_yorum = ""

        for m in s.diyalog:
            st.chat_message("assistant" if m["rol"] == OGRETMEN else "user").markdown(
                f"**{m['rol']}:** {m['metin']}"
            )

        if s.hedef_ses:
            ses_cal(s.hedef_ses, kod, 0.9)
            s.hedef_ses = ""

        tekrar = s.get("tekrar_cumlesi", "")
        son_ogretmen = next(
            (m for m in reversed(s.diyalog) if m["rol"] == OGRETMEN),
            s.diyalog[-1],
        )

        if tekrar:
            st.warning(
                "🔁 **Öğretmen Tekrar İstiyor — Aşağıdaki doğru halini dinle ve tekrar söyle:**\n\n"
                f"### `{tekrar}`"
            )
            if st.button("🔊 Öğretmenin Doğru Telaffuzunu Tekrar Dinle"):
                ses_cal(tekrar, kod, 0.8)

        if s.sohbet_yorum:
            st.info(s.sohbet_yorum)

        if st.button("🔊 Sohbet Yanıtını Dinle"):
            okunacak = tekrar or son_ogretmen.get("ses") or son_ogretmen["metin"].split("\n\n", 1)[0]
            ses_cal(okunacak, kod, 0.9)

        if api_key:
            son_soru = son_ogretmen["metin"].split("\n")[0]
        if tekrar:
                talimat = (
                    f"Sen sabırlı, Türkçe de bilen uzman bir {ad} aksan öğretmenisin. Öğrenci az önce hata yapmıştı ve şimdi şu cümleyi tekrar etmesi gerekiyordu: '{tekrar}'. "
                    "Ses kaydını dikkatle dinle: Aksanı ve telaffuzu artık anlaşılır ve doğruysa DURUM kısmına [TAMAM] yaz, hâlâ aksan/kelime hatası varsa veya öğrenci Türkçe bir şey sorduysa [TEKRAR] yaz. "
                    f"Format: DURUM: <[TAMAM] veya [TEKRAR]> | KOC: <Öğrenci Türkçe soru sorduysa önce Türkçe cevabını ver, ardından aksan geri bildirimini Türkçe yaz> | DOGRU: <{tekrar}> | SORU: <Eğer [TAMAM] ise {ad} dilinde yeni devam sorusu, [TEKRAR] ise boş bırak> | CEVIRI: <Yeni sorunun Türkçe çevirisi>"
                )
        else:
                talimat = (
                    f"Sen {isim} ({seviye}) ile '{alan}' alanında '{s.konu}' konusunda konuşan, Türkçe açıklamalar yapabilen uzman bir {ad} öğretmenisin. "
                    f"Az önce öğrenciye şunu sordun: '{son_soru}'. Öğrencinin sesli cevabını dinle:\n"
                    f"1. Eğer öğrenci Türkçe konuştuysa veya Türkçe yardım/kelime sorduysa: DURUM kısmına [TEKRAR] yaz, KOC kısmında Türkçe olarak sorusuna yanıt ver ve söylemek istediği cümlenin doğru {ad} karşılığını DOGRU kısmına yaz ki tekrar etsin.\n"
                    f"2. Eğer öğrenci {ad} konuştu ama aksan/kelime/gramer hatası yaptıysa: DURUM kısmına [TEKRAR] yaz, KOC kısmında hatasını Türkçe açıkla ve doğru {ad} halini DOGRU kısmına yaz.\n"
                    f"3. Eğer öğrenci {ad} dilinde akıcı ve doğru cevap verdiyse: DURUM kısmına [TAMAM] yaz ve sohbeti sürdüren yeni bir {ad} sorusu sor.\n"
                    f"Format: DURUM: <[TAMAM] veya [TEKRAR]> | KOC: <Türkçe açıklama / yardım cevabı> | DOGRU: <Doğru {ad} cümlesi> | SORU: <Eğer [TAMAM] ise {ad} dilinde yeni soru, [TEKRAR] ise boş bırak> | CEVIRI: <Yeni sorunun Türkçe çevirisi>"
                )

        if      alan == ALANLAR[1]:
                talimat += " Yalnızca dil alıştırması yap; tanı, tedavi veya doz önerisi verme."

                metin = sesli_yanit(
                f"🎤 {ad} cevap ver veya düzeltmeyi tekrar et:",
                "sim",
                talimat,
                "Öğretmen aksanını ve cümleni inceliyor...",
            )
        if      metin is not None:
                durum = parca_al(metin, "DURUM:").upper()
        if not  durum:
                    s.hata = "Sohbet yanıtı okunamadı. Lütfen tekrar dene."
                    st.rerun()
                    koc = parca_al(metin, "KOC:")
                    dogru_hal = parca_al(metin, "DOGRU:")
                    yeni_soru = parca_al(metin, "SORU:")
                    ceviri = parca_al(metin, "CEVIRI:")

                        if "[TEKRAR]" in durum and dogru_hal:
                    s.tekrar_cumlesi = dogru_hal
                    s.diyalog.append(
                        {"rol": f"{isim} (Sen)", "metin": "🎤 *(Hatalı telaffuz — düzeltme bekleniyor)*"}
                    )
                    s.sohbet_yorum = f"🎯 **Öğretmen Düzeltmesi:** {koc}"
                    s.hedef_ses = dogru_hal
                else:
                    s.tekrar_cumlesi = ""
                    s.diyalog.append(
                        {"rol": f"{isim} (Sen)", "metin": f"🎤 *({dogru_hal or 'Doğru telaffuz'})*"}
                    )
                    if yeni_soru:
                        soru_tam = f"{yeni_soru}\n\n🇹🇷 *({ceviri})*" if ceviri else yeni_soru
                        s.diyalog.append({"rol": OGRETMEN, "metin": soru_tam, "ses": yeni_soru})
                        s.hedef_ses = yeni_soru
                    s.sohbet_yorum = f"✅ **Harika Aksan!** {koc}"
                st.rerun()
        else:
            st.warning("👈 Sohbet için sol menüden Gemini API anahtarını gir.")
