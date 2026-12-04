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
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=35_000),
        ) as client:
            for model in MODEL_LISTESI:
                try:
                    yanit = client.models.generate_content(
                        model=model, contents=icerik
                    )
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

                if metin:
                    return metin, ""

                return "", "Gemini boş yanıt döndürdü. Lütfen tekrar dene."

    except Exception:
        return "", "Gemini isteği tamamlanamadı. Bağlantını ve paket kurulumunu kontrol et."

    return "", son_hata


kayitlar = kayit_yukle()
s = st.session_state

TELAFFUZ_MODU = "🎯 Akıcı Telaffuz Koçu"
SOHBET_MODU = "🗣️ Canlı Karşılıklı Sohbet"
GENEL_ALAN = "🌍 Genel Hayat & Sosyal Sohbet"
SEVIYE_SIRASI = ("A1", "A2", "B1", "B2", "C1")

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
    ses_buf = io.BytesIO()
    gTTS(text=temiz, lang=dil_kisa, slow=(hiz < 0.7)).write_to_fp(ses_buf)
    cihaz = st.context.headers.get("User-Agent", "").lower()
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


def ai_dersler_uret(api_key, ad, seviye, alan, adet=20):
    istek = (
        f"Sen uzman bir {ad} eğitmenisin. '{alan}' alanında, {seviye} seviyesinde {adet} adet gerçekçi cümle üret. "
        f"Format (tam olarak {adet} satır): CUMLE: <{ad} cümle> | TR: <Türkçe çeviri + [Kelimeler: k1=a1, k2=a2]>"
    )
    yanit = guvenli_gemini(api_key, istek)
    sonuc = []
    for satir in yanit.splitlines():
        if "CUMLE:" in satir and "TR:" in satir:
            c = satir.split("CUMLE:")[1].split("|")[0].strip()
            t = satir.split("TR:")[1].strip()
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


if s.isim and s.adim == "egitim":
    st.sidebar.success(f"👤 **{s.isim}**\n\n🌐 {s.dil} | Seviye: **{s.seviye}**")

        if st.session_state.mod == "🎯 Akıcı Telaffuz Koçu":
        hafiza_anahtari = f"ai_liste20_{ad}_{seviye}_{alan}"
        if hafiza_anahtari in st.session_state:
            liste = st.session_state[hafiza_anahtari]
        else:
            if not api_key:
                st.warning("👈 Sol menüden (`>>`) API anahtarını yapıştır.")
                st.stop()
            with st.spinner(f"{seviye} seviyesi 20 aşamalı müfredat hazırlanıyor..."):
                temel = v["dersler"].get(seviye, []) if alan == "🌍 Genel Hayat & Sosyal Sohbet" else []
                eksik = max(0, 20 - len(temel))
                ek_dersler = ai_dersler_uret(api_key, ad, seviye, alan, adet=eksik) if eksik > 0 else []
                liste = (temel + ek_dersler)[:20]
            st.session_state[hafiza_anahtari] = liste

        if st.session_state.ders > len(liste):
            st.session_state.ders = 1

        ham_c, ham_tr = liste[st.session_state.ders - 1]
        cumle, anlam = ham_c.replace("{isim}", isim), ham_tr.replace("{isim}", isim)
        sadece_tr = anlam.split("[Kelimeler:")[0].strip()

        # AŞAMA BELİRLEME (1-10: Telaffuz | 11-19: Sözlü Çeviri | 20: Kur Bitirme Finali)
        if st.session_state.ders <= 10:
            asama_adi = "📖 1. Aşama: Telaffuz & Okuma Pratiği"
            st.title(f"🎯 {isim} — {ad} ({seviye}) Ders {st.session_state.ders}/20")
            st.caption(f"{asama_adi} | Alan: **{alan}**")
            st.info(f"### `{cumle}`\n\n🇹🇷 **Türkçe Anlamı:** *{anlam}*")
            b1, b2 = st.columns(2)
            if b1.button("🔊 Doğal Hızda Dinle"):
                ses_cal(cumle, kod, 0.9)
            if b2.button("🐢 Yavaş Dinle"):
                ses_cal(cumle, kod, 0.6)
        elif st.session_state.ders < 20:
            asama_adi = "🧠 2. Aşama: Ezbersiz Sözlü Çeviri Sınavı"
            st.title(f"🧠 {isim} — {ad} ({seviye}) Ders {st.session_state.ders}/20")
            st.caption(f"{asama_adi} | Alan: **{alan}**")
            st.warning(f"Aşağıdaki Türkçe cümleyi **ekranda metin görmeden {ad} diline çevirip** mikrofona söyle:\n\n### 🇹🇷 \"{sadece_tr}\"")
        else:
            asama_adi = "🏆 3. Aşama: KUR BİTİRME FİNAL SINAVI"
            st.title(f"🏆 {isim} — {ad} ({seviye}) Kur Bitirme Finali (20/20)")
            st.error(f"**Üst Kura Geçiş Sınavı:** Bu cümleyi hem doğru gramerle **{ad}** diline çevir hem de akıcı bir aksanla oku:\n\n### 🇹🇷 \"{sadece_tr}\"")

        if st.session_state.yorum:
            st.markdown(st.session_state.yorum)

        if api_key:
            ses = st.audio_input("🎤 Mikrofona bas ve cevabını sesli söyle:", key=f"mic_{st.session_state.sayac}")
            if ses is not None:
                ses_bytes = ses.read()
                if len(ses_bytes) < 4000 or ses_bytes == st.session_state.get("son_ses"):
                    st.warning("⚠️ Yeni ve net bir ses kaydı alınamadı, lütfen tekrar mikrofona basın.")
                    st.stop()
                st.session_state.son_ses = ses_bytes

                if st.session_state.ders <= 10:
                    talimat = f"Sen çok dikkatli bir {ad} telaffuz öğretmenisin. Hedef cümle: '{cumle}'. Ses kaydını dinle: Tüm kelimeler doğru ve akıcıysa [GECTI], tek bir hata bile varsa [GECEMEZ] yaz. Format: EKRAN: <Türkçe detaylı analiz>"
                elif st.session_state.ders < 20:
                    talimat = f"Sen {ad} sözlü çeviri sınavı uzmanısın. Türkçe cümle: '{sadece_tr}' (Örnek doğru çeviri: '{cumle}'). Öğrenci yabancı metni görmeden aklından çevirip sesli söyledi. Anlam ve gramer {seviye} seviyesine uygunsa [GECTI], yanlış/eksikse [GECEMEZ] yaz ve doğru çeviriyi göster. Format: EKRAN: <Türkçe değerlendirme>"
                else:
                    talimat = f"Sen tavizsiz bir {ad} Kur Bitirme Final Jürisisin! Türkçe cümle: '{sadece_tr}' (Beklenen: '{cumle}'). Bu sınavı geçen öğrenci bir üst kura yükselecek. Sadece gerçekten hatasız, akıcı ve grameri doğru bir çeviri yapıldıysa [GECTI] yaz, en ufak eksikte [GECEMEZ] yaz. Format: EKRAN: <Jüri puanı ve Türkçe detaylı değerlendirme>"

                with st.spinner("Cevabın değerlendiriliyor..."):
                    metin = guvenli_gemini(api_key, [types.Part.from_bytes(data=ses_bytes, mime_type="audio/wav"), talimat])
                    if not metin:
                        st.warning("⏳ Sunucu yoğun, birkaç saniye bekleyip tekrar deneyin.")
                        st.stop()
                    ekran_temiz = metin.split("EKRAN:")[1].strip() if "EKRAN:" in metin else metin
                    ekran_temiz = ekran_temiz.replace("[GECTI]", "").replace("[GECEMEZ]", "").strip()
                    st.session_state.sayac += 1

                    if "[GECTI]" in metin.upper():
                        if st.session_state.ders < 20:
                            st.session_state.ders += 1
                            st.session_state.yorum = f"✅ **Başarılı! Ders {st.session_state.ders}/20 açıldı.**\n\n{ekran_temiz}"
                        elif st.session_state.seviye == "A1":
                            st.session_state.seviye, st.session_state.ders = "A2", 1
                            st.session_state.yorum = f"🏆 **TEBRİKLER! A1 Kur Bitirme Sınavını Geçtin ve A2 Kuruna Yükseldin!**\n\n{ekran_temiz}"
                        elif st.session_state.seviye == "A2":
                            st.session_state.seviye, st.session_state.ders = "B1", 1
                            st.session_state.yorum = f"🏆 **TEBRİKLER! A2 Kur Bitirme Sınavını Geçtin ve B1 Kuruna Yükseldin!**\n\n{ekran_temiz}"
                        elif st.session_state.seviye == "B1":
                            st.session_state.seviye, st.session_state.ders = "B2", 1
                            st.session_state.yorum = f"🚀 **MUHTEŞEM! B1 Kur Bitirme Sınavını Geçtin ve B2 İleri Kuruna Yükseldin!**\n\n{ekran_temiz}"
                        else:
                            st.session_state.seviye, st.session_state.ders = "C1", 1
                            st.session_state.yorum = f"👑 **C1 (Ustalık Kuru) — Yeni 20 Aşamalı Müfredat Başladı!**\n\n{ekran_temiz}"
                        ilerlemeyi_kaydet()
                    else:
                        st.session_state.yorum = f"⛔ **Henüz Geçemedin — Tekrar Dene:**\n\n{ekran_temiz}"
                    st.rerun()
        else:
            st.warning("👈 Sol menüden (`>>`) API anahtarını yapıştır.")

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
        liste = v["dersler"].get(seviye, []) if alan == GENEL_ALAN else []
        liste_kodu = f"{seviye}|{alan}"
        hafiza_anahtari = f"ai_liste_{isim}_{kod}_{liste_kodu}"
        uretildi = False

        if not liste:
            liste = s.get(hafiza_anahtari) or kayitli_dersleri_al(liste_kodu)

            if not liste:
                if not api_key:
                    st.warning("👈 Bu dersleri hazırlamak için sol menüden Gemini API anahtarını gir.")
                    st.stop()

                try:
                    with st.spinner(f"{alan} — {seviye} dersleri hazırlanıyor..."):
                        liste = ai_dersler_uret(api_key, ad, seviye, alan, adet=8)
                except RuntimeError as hata:
                    st.error(str(hata))
                    st.button("🔄 Tekrar Dene", key="ders_tekrar")
                    st.stop()

                uretildi = True

            s[hafiza_anahtari] = liste

        if type(s.ders) is not int or not 1 <= s.ders <= len(liste):
            s.ders = 1

        if uretildi and not ilerlemeyi_kaydet(
            seviye, s.ders, liste_kodu=liste_kodu, liste=liste
        ):
            st.warning(s.hata)
            s.hata = ""

        ham_c, ham_tr = liste[s.ders - 1]
        cumle = ham_c.replace("{isim}", isim)
        anlam = ham_tr.replace("{isim}", isim)

        st.title(f"🎯 {isim} — {ad} ({seviye}) Ders {s.ders}/{len(liste)}")
        st.caption(f"Alan: **{alan}**")
        st.info(f"### `{cumle}`\n\n🇹🇷 **Türkçe Anlamı:** *{anlam}*")

        tarayicidan_dinlet(
            cumle,
            kod,
            (
                ("🔊 Doğal Hızda Dinle", 0.9, "#1565c0"),
                ("🐢 Yavaş Dinle", 0.6, "#00897b"),
            ),
        )

        if s.yorum:
            st.markdown(s.yorum)

        if api_key:
            talimat = (
                f"Sen {ad} telaffuz koçusun. Hedef cümle: {cumle}\n"
                "Yanıtına tek bir etiketle başla: Okuma doğru ve anlaşılırsa [GECTI], "
                "düzeltme gerekiyorsa [GECEMEZ], kayıt değerlendirilemiyorsa [YENIDEN]. "
                "Yalnızca aksan farklılığını hata sayma. "
                "Etiketten sonra şu biçimi kullan: "
                "SES: Türkçe tek cümle geri bildirim | EKRAN: Türkçe kısa düzeltme veya övgü."
            )
            metin = sesli_yanit(
                "🎤 Mikrofona bas ve cümleyi oku:", "mic", talimat, "Kontrol ediliyor..."
            )

            if metin is not None:
                durum, govde = durum_ayir(metin)
                if durum not in ("GECTI", "GECEMEZ", "YENIDEN"):
                    s.hata = "Geçerli bir telaffuz sonucu alınamadı. Lütfen tekrar dene."
                    st.rerun()

                s.tr_ses = parca_al(govde, "SES:")
                ekran = parca_al(govde, "EKRAN:") or govde

                if durum == "GECTI":
                    yeni_seviye, yeni_ders = seviye, s.ders + 1

                    if yeni_ders <= len(liste):
                        baslik = f"✅ **Harika! Ders {yeni_ders} açıldı.**"
                    else:
                        yeni_ders = 1
                        idx = SEVIYE_SIRASI.index(seviye)

                        if idx + 1 < len(SEVIYE_SIRASI):
                            yeni_seviye = SEVIYE_SIRASI[idx + 1]
                            baslik = (
                                f"🏆 **{seviye} dersleri tamamlandı. "
                                f"{yeni_seviye} Ders 1 açıldı!**"
                            )
                        else:
                            baslik = "👑 **C1 derslerini tamamladın! İstersen baştan tekrar edebilirsin.**"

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
        st.caption(f"Seviye: **{seviye}** | Alan: **{alan}** | Konu: **{st.session_state.konu}**")
        if len(st.session_state.diyalog) == 0:
            st.session_state.yorum = ""
            st.session_state.tekrar_cumlesi = ""
            g_yabanci, g_tr = v["giris"]
            st.session_state.diyalog.append({"rol": "Öğretmen", "metin": f"{g_yabanci}\n\n🇹🇷 *({g_tr})*"})
            st.session_state.hedef_ses = g_yabanci

        for m in st.session_state.diyalog:
            st.chat_message("assistant" if m["rol"] == "Öğretmen" else "user").markdown(f"**{m['rol']}:** {m['metin']}")

        if st.session_state.hedef_ses:
            ses_cal(st.session_state.hedef_ses, kod, 0.85)
            st.session_state.hedef_ses = ""

        if st.session_state.get("tekrar_cumlesi"):
            st.warning(f"🔁 **Öğretmen Tekrar İstiyor — Aşağıdaki doğru halini dinle ve tekrar söyle:**\n\n### `{st.session_state.tekrar_cumlesi}`")
            if st.button("🔊 Öğretmenin Doğru Telaffuzunu Tekrar Dinle"):
                ses_cal(st.session_state.tekrar_cumlesi, kod, 0.8)

        if st.session_state.yorum:
            st.info(st.session_state.yorum)

        if api_key:
            ses = st.audio_input(f"🎤 {ad} cevap ver veya düzeltmeyi tekrar et:", key=f"sim_{st.session_state.sayac}")
            if ses is not None:
                ses_bytes = ses.read()
                if len(ses_bytes) < 4000 or ses_bytes == st.session_state.get("son_ses"):
                    st.warning("⚠️ Yeni ve net bir ses kaydı alınamadı, lütfen tekrar mikrofona basın.")
                    st.stop()
                st.session_state.son_ses = ses_bytes

                son_soru = st.session_state.diyalog[-1]["metin"].split("\n")[0]
                beklenen_tekrar = st.session_state.get("tekrar_cumlesi", "")

                if beklenen_tekrar:
                    talimat = (
                        f"Sen sabırlı ve titiz bir {ad} aksan öğretmenisin. Öğrenci az önce hata yapmıştı ve şimdi şu doğru cümleyi tekrar etmesi gerekiyordu: '{beklenen_tekrar}'. "
                        "Ses kaydını dikkatle dinle: Aksanı ve telaffuzu artık anlaşılır ve doğruysa [TAMAM] yaz, hâlâ aksan/kelime hatası varsa [TEKRAR] yaz. "
                        "Format: DURUM: <[TAMAM] veya [TEKRAR]> | KOC: <Türkçe aksan geri bildirimi> | DOGRU: <{beklenen_tekrar}> | SORU: <Eğer [TAMAM] ise {ad} dilinde yeni devam sorusu, [TEKRAR] ise boş bırak> | CEVIRI: <Yeni sorunun Türkçe çevirisi>"
                    )
                else:
                    talimat = (
                        f"Sen {isim} ({seviye}) ile '{alan}' alanında '{st.session_state.konu}' konusunda konuşan birebir {ad} öğretmenisin. "
                        f"Az önce öğrenciye şunu sordun: '{son_soru}'. Öğrencinin sesli cevabını dinle: "
                        "Eğer aksan hatası, kelime telaffuz bozukluğu veya gramer hatası varsa YENİ SORU SORMA, DURUM kısmına [TEKRAR] yaz ve öğrencinin kurmak istediği cümlenin en doğal/doğru halini DOGRU kısmına yaz ki öğrenci tekrar etsin. "
                        "Eğer telaffuz ve cümle gayet akıcı ve doğruysa DURUM kısmına [TAMAM] yaz ve sohbeti ilerleten yeni bir soru sor. "
                        "Format: DURUM: <[TAMAM] veya [TEKRAR]> | KOC: <Türkçe aksan ve gramer analizi> | DOGRU: <Öğrencinin cümlesinin doğru/doğal {ad} hali> | SORU: <Eğer [TAMAM] ise {ad} dilinde yeni soru, [TEKRAR] ise boş bırak> | CEVIRI: <Yeni sorunun Türkçe çevirisi>"
                    )

                with st.spinner("Öğretmenin aksanını ve cümleni inceliyor..."):
                    metin = guvenli_gemini(api_key, [types.Part.from_bytes(data=ses_bytes, mime_type="audio/wav"), talimat])
                    if not metin:
                        st.warning("⏳ Sunucu yoğun, birkaç saniye bekleyip tekrar deneyin.")
                        st.stop()

                    durum = metin.split("DURUM:")[1].split("|")[0].strip() if "DURUM:" in metin else "[TAMAM]"
                    koc = metin.split("KOC:")[1].split("|")[0].strip() if "KOC:" in metin else ""
                    dogru_hal = metin.split("DOGRU:")[1].split("|")[0].strip() if "DOGRU:" in metin else ""
                    yeni_soru = metin.split("SORU:")[1].split("|")[0].strip() if "SORU:" in metin else ""
                    ceviri = metin.split("CEVIRI:")[1].strip() if "CEVIRI:" in metin else ""

                    st.session_state.sayac += 1
                    if "[TEKRAR]" in durum.upper() and dogru_hal:
                        st.session_state.tekrar_cumlesi = dogru_hal
                        st.session_state.diyalog.append({"rol": f"{isim} (Sen)", "metin": "🎤 *(Hatalı telaffuz — düzeltme bekleniyor)*"})
                        st.session_state.yorum = f"🎯 **Öğretmen Düzeltmesi:** {koc}"
                        st.session_state.hedef_ses = dogru_hal
                    else:
                        st.session_state.tekrar_cumlesi = ""
                        st.session_state.diyalog.append({"rol": f"{isim} (Sen)", "metin": f"🎤 *({dogru_hal or 'Doğru telaffuz'})*"})
                        if yeni_soru:
                            soru_tam = f"{yeni_soru}\n\n🇹🇷 *({ceviri})*" if ceviri else yeni_soru
                            st.session_state.diyalog.append({"rol": "Öğretmen", "metin": soru_tam})
                            st.session_state.hedef_ses = yeni_soru
                        st.session_state.yorum = f"✅ **Harika Aksan!** {koc}"
                    st.rerun()


        if not s.diyalog:
            g_yabanci, g_tr = v["giris"]
            s.diyalog.append(
                {
                    "rol": "Partner",
                    "metin": f"{g_yabanci}\n\n🇹🇷 ({g_tr})",
                    "ses": g_yabanci,
                }
            )
            s.hedef_ses = g_yabanci

        for m in s.diyalog:
            rol = "assistant" if m["rol"] == "Partner" else "user"
            st.chat_message(rol).markdown(f"**{m['rol']}:** {m['metin']}")

        son_partner = s.diyalog[-1]
        dinle = st.button("🔊 Sohbet Yanıtını Dinle")

        if s.hedef_ses or dinle:
            okunacak = (
                s.hedef_ses
                or son_partner.get("ses")
                or son_partner["metin"].split("\n\n", 1)[0]
            )
            s.hedef_ses = ""
            ses_cal(okunacak, kod, 0.9)

        if s.sohbet_yorum:
            st.info(s.sohbet_yorum)

        if api_key:
            talimat = (
                f"Sen {isim} ({seviye}) ile '{alan}' alanında '{s.konu}' konusunda "
                f"sohbet eden bir {ad} partneri ve dil koçusun. "
                f"Son mesajın: {son_partner['metin']}\n"
                "Öğrencinin sesini dinle ve yalnızca şu biçimde yanıt ver: "
                "KOC: Türkçe kısa öneri | "
                f"PARTNER: {ad} dilinde doğal bir yanıt veya soru | "
                "CEVIRI: partner yanıtının Türkçe çevirisi. "
                "Ses anlaşılmadıysa cevabı uydurma; öğrenciden tekrar etmesini iste."
            )
            if alan == ALANLAR[1]:
                talimat += " Yalnızca dil alıştırması yap; tanı, tedavi veya doz önerisi verme."

            metin = sesli_yanit(
                f"🎤 {ad} cevap ver (Mikrofona bas):", "sim", talimat, "Dinleniyor..."
            )

            if metin is not None:
                koc = parca_al(metin, "KOC:")
                partner = parca_al(metin, "PARTNER:")
                ceviri = parca_al(metin, "CEVIRI:")

                if not partner:
                    s.hata = "Sohbet yanıtı okunamadı. Lütfen tekrar dene."
                else:
                    partner_tam = f"{partner}\n\n🇹🇷 ({ceviri})" if ceviri else partner
                    s.diyalog.extend(
                        [
                            {"rol": f"{isim} (Sen)", "metin": "🎤 (Sesli yanıt)"},
                            {"rol": "Partner", "metin": partner_tam, "ses": partner},
                        ]
                    )
                    s.sohbet_yorum = f"💡 **Koçun Önerisi:** {koc}" if koc else ""
                    s.hedef_ses = partner

                st.rerun()
        else:
            st.warning("👈 Sohbet için sol menüden Gemini API anahtarını gir.")
