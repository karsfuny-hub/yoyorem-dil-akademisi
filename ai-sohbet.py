import json
import os
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
import time

st.set_page_config(page_title="AI Evrensel Dil Akademisi", page_icon="🎓")
KAYIT_DOSYASI = "ogrenci_kayit.json"


def kayit_yukle():
    if os.path.exists(KAYIT_DOSYASI):
        with open(KAYIT_DOSYASI, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def kayit_sakla(veri):
    with open(KAYIT_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


kayitlar = kayit_yukle()


for k, v in [("adim", "giris"), ("isim", ""), ("dil", "🇩🇪 Almanca"), ("seviye", "A1"), ("ders", 1), ("mod", "🎯 Akıcı Telaffuz Koçu"), ("konu", "☕ Günlük Hayat & Sosyal Sohbet"), ("yorum", ""), ("tr_ses", ""), ("hedef_ses", ""), ("sayac", 0), ("diyalog", [])]:
    if k not in st.session_state:
        st.session_state[k] = v


api_key = st.sidebar.text_input("🔑 Gemini API Anahtarı:", type="password")
def guvenli_gemini(client, icerik):
    for m in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            return client.models.generate_content(model=m, contents=icerik).text
        except Exception:
            continue
    return None

KONULAR = ["☕ Günlük Hayat & Sosyal Sohbet", "💼 İş Dünyası & Kariyer", "✈️ Seyahat & Kültür", "🍽️ Restoran & Alışveriş", "🎯 Serbest Konuşma (Her Konuda)"]
MODEL = "gemini-3.5-flash-lite"
SEVIYE_SIRASI = ["A1", "A2", "B1", "B2", "C1"]


DIL_VERI = {
    "🇩🇪 Almanca": {
        "kod": "de-DE", "ad": "Almanca",
        "test": ("Könnten Sie mir bitte sagen, wie spät es ist und wo der Bahnhof liegt?", "Bana saatin kaç olduğunu ve tren istasyonunun nerede olduğunu söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Hallo, ich heiße {isim}.", "Merhaba, benim adım {isim}."),
                ("Ich wohne in der Türkei.", "Türkiye'de yaşıyorum."),
                ("Wie geht es Ihnen heute?", "Bugün nasılsınız?"),
                ("Ich lerne gerade Deutsch.", "Şu anda Almanca öğreniyorum."),
                ("Woher kommen Sie?", "Nerelisiniz?"),
                ("Ich möchte bitte ein Glas Wasser.", "Bir bardak su rica ediyorum."),
                ("Wie viel kostet das?", "Bunun fiyatı ne kadar?"),
                ("Vielen Dank für Ihre Hilfe.", "Yardımınız için çok teşekkür ederim.")
            ],
            "A2": [
                ("Könnten Sie das bitte etwas langsamer wiederholen?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Entschuldigung, wie komme ich zum Zentrum?", "Affedersiniz, merkeze nasıl gidebilirim?"),
                ("Ich möchte gerne einen Kaffee bestellen.", "Bir kahve sipariş etmek istiyorum."),
                ("Das Wetter ist heute wirklich wunderbar.", "Bugün hava gerçekten harika."),
                ("Ich habe morgen einen wichtigen Termin.", "Yarın önemli bir randevum var."),
                ("Können Sie mir ein gutes Restaurant empfehlen?", "Bana iyi bir restoran tavsiye edebilir misiniz?"),
                ("Ich interessiere mich sehr für Geschichte und Kultur.", "Tarih ve kültürle çok ilgileniyorum."),
                ("Es war sehr schön, Sie kennenzulernen.", "Sizinle tanışmak çok güzeldi.")
            ],
            "B1": [
                ("Meiner Meinung nach ist das eine ausgezeichnete Idee.", "Bence bu mükemmel bir fikir."),
                ("Ich arbeite derzeit an einem sehr interessanten Projekt.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Könnten wir das Thema morgen genauer besprechen?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Obwohl es regnet, gehen wir heute spazieren.", "Yağmur yağmasına rağmen bugün yürüyüşe çıkıyoruz."),
                ("Ich bin davon überzeugt, dass wir eine Lösung finden werden.", "Bir çözüm bulacağımıza yürekten inanıyorum."),
                ("Könnten Sie mir bitte weitere Informationen darüber geben?", "Bana bu konuda daha fazla bilgi verebilir misiniz?"),
                ("Es ist mir wichtig, meine Sprachkenntnisse ständig zu verbessern.", "Dil becerilerimi sürekli geliştirmek benim için önemli."),
                ("Vielen Dank für Ihre Zeit und das angenehme Gespräch.", "Vaktiniz ve bu güzel sohbet için çok teşekkür ederim.")
            ]
        },
        "giris": ("Hallo! Schön, dass du da bist. Wie läuft dein Tag heute so?", "Merhaba! Burada olman ne güzel. Bugün günün nasıl geçiyor?")
    },
    "🇬🇧 İngilizce": {
        "kod": "en-US", "ad": "İngilizce",
        "test": ("Could you please tell me what time it is and how to get to the city center?", "Bana saatin kaç olduğunu ve şehir merkezine nasıl gideceğimi söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Hello, my name is {isim}.", "Merhaba, benim adım {isim}."),
                ("I live in Turkey.", "Türkiye'de yaşıyorum."),
                ("How are you doing today?", "Bugün nasılsın?"),
                ("I am practicing my English.", "İngilizce pratiği yapıyorum."),
                ("Where are you from?", "Nerelisiniz?"),
                ("I would like a glass of water, please.", "Lütfen bir bardak su istiyorum."),
                ("How much does this cost?", "Bunun fiyatı ne kadar?"),
                ("Thank you very much for your help.", "Yardımınız için çok teşekkür ederim.")
            ],
            "A2": [
                ("Could you please repeat that a bit slower?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Excuse me, how can I get to the train station?", "Affedersiniz, tren istasyonuna nasıl gidebilirim?"),
                ("I would like to order a cup of coffee.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("The weather is really nice today.", "Bugün hava gerçekten çok güzel."),
                ("I have an important meeting tomorrow morning.", "Yarın sabah önemli bir toplantım var."),
                ("Can you recommend a good local restaurant?", "İyi bir yerel restoran tavsiye edebilir misiniz?"),
                ("I am really interested in learning new languages.", "Yeni diller öğrenmekle gerçekten ilgileniyorum."),
                ("It was a pleasure meeting you today.", "Bugün sizinle tanışmak bir zevkti.")
            ],
            "B1": [
                ("From my perspective, this is the most effective solution.", "Benim bakış açıma göre bu en etkili çözüm."),
                ("I am currently working on improving my communication skills.", "Şu anda iletişim becerilerimi geliştirmek üzerinde çalışıyorum."),
                ("Could we discuss this topic in more detail tomorrow?", "Bu konuyu yarın daha detaylı tartışabilir miyiz?"),
                ("Even though it is challenging, I enjoy learning every day.", "Zorlayıcı olmasına rağmen her gün öğrenmekten keyif alıyorum."),
                ("I am confident that we will achieve great results together.", "Birlikte harika sonuçlar elde edeceğimize eminim."),
                ("Could you please provide me with some additional details?", "Bana biraz daha ek bilgi sağlayabilir misiniz?"),
                ("Developing fluency requires consistent daily practice.", "Akıcılık geliştirmek düzenli günlük pratik gerektirir."),
                ("Thank you very much for your time and this great conversation.", "Zamanınız ve bu harika sohbet için çok teşekkür ederim.")
            ]
        },
        "giris": ("Hi there! Glad to see you. How is your day going so far?", "Selam! Seni gördüğüme sevindim. Bugün günün şu ana kadar nasıl gidiyor?")
    },
    "🇷🇺 Rusça": {
        "kod": "ru-RU", "ad": "Rusça",
        "test": ("Не могли бы вы подсказать, который час и как пройти к центру города?", "Saatin kaç olduğunu ve şehir merkezine nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Привет, меня зовут {isim}.", "Merhaba, benim adım {isim}."),
                ("Я живу в Турции.", "Türkiye'de yaşıyorum."),
                ("Как у вас сегодня дела?", "Bugün nasılsınız?"),
                ("Я изучаю русский язык.", "Rusça öğreniyorum."),
                ("Откуда вы приехали?", "Nereden geldiniz?"),
                ("Принесите, пожалуйста, стакан воды.", "Lütfen bir bardak su getirin."),
                ("Сколько это стоит?", "Bunun fiyatı ne kadar?"),
                ("Большое спасибо за вашу помощь.", "Yardımınız için çok teşekkür ederim.")
            ],
            "A2": [
                ("Не могли бы вы повторить это немного медленнее?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Извините, как пройти к вокзалу?", "Affedersiniz, tren istasyonuna nasıl gidilir?"),
                ("Я хотел бы заказать чашку кофе.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("Сегодня действительно прекрасная погода.", "Bugün gerçekten harika bir hava var."),
                ("Завтра утром у меня важная встреча.", "Yarın sabah önemli bir toplantım var."),
                ("Не подскажете хороший ресторан поблизости?", "Yakınlarda iyi bir restoran önerebilir misiniz?"),
                ("Мне очень нравится изучать иностранные языки.", "Yabancı dil öğrenmek çok hoşuma gidiyor."),
                ("Было очень приятно с вами познакомиться.", "Sizinle tanışmak çok güzeldi.")
            ],
            "B1": [
                ("На мой взгляд, это отличное и правильное решение.", "Bence bu harika ve doğru bir karar."),
                ("Сейчас я работаю над одним очень интересным проектом.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Можем ли мы обсудить эту тему подробнее завтра?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Несмотря на трудности, мы добились отличного результата.", "Zorluklara rağmen harika bir sonuç elde ettik."),
                ("Я уверен, что мы сможем найти лучшее решение.", "En iyi çözümü bulabileceğimize eminim."),
                ("Не могли бы вы предоставить более подробную информацию?", "Daha detaylı bilgi verebilir misiniz?"),
                ("Для свободного общения нужна ежедневная практика.", "Akıcı iletişim için günlük pratik gereklidir."),
                ("Большое спасибо за ваше время и приятную беседу.", "Vaktiniz ve keyifli sohbetiniz için çok teşekkür ederim.")
            ]
        },
        "giris": ("Привет! Рад тебя видеть. Как проходит твой день?", "Merhaba! Seni gördüğüme sevindim. Günün nasıl geçiyor?")
    },
    "🇫🇷 Fransızca": {
        "kod": "fr-FR", "ad": "Fransızca",
        "test": ("Pourriez-vous me dire quelle heure il est et comment aller au centre-ville ?", "Bana saatin kaç olduğunu ve şehir merkezine nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Bonjour, je m'appelle {isim}.", "Merhaba, benim adım {isim}."),
                ("J'habite en Turquie.", "Türkiye'de yaşıyorum."),
                ("Comment allez-vous aujourd'hui ?", "Bugün nasılsınız?"),
                ("J'apprends le français.", "Fransızca öğreniyorum."),
                ("D'où venez-vous ?", "Nerelisiniz?"),
                ("Je voudrais un verre d'eau, s'il vous plaît.", "Lütfen bir bardak su istiyorum."),
                ("Combien ça coûte ?", "Bu ne kadar?"),
                ("Merci beaucoup pour votre aide.", "Yardımınız için çok teşekkür ederim.")
            ],
            "A2": [
                ("Pourriez-vous répéter cela un peu plus lentement ?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Excusez-moi, comment aller à la gare ?", "Affedersiniz, tren istasyonuna nasıl gidilir?"),
                ("Je voudrais commander un café, s'il vous plaît.", "Lütfen bir kahve sipariş etmek istiyorum."),
                ("Le temps est vraiment magnifique aujourd'hui.", "Bugün hava gerçekten muhteşem."),
                ("J'ai un rendez-vous important demain matin.", "Yarın sabah önemli bir randevum var."),
                ("Pouvez-vous me recommander un bon restaurant ?", "Bana iyi bir restoran tavsiye edebilir misiniz?"),
                ("J'aime beaucoup découvrir de nouvelles cultures.", "Yeni kültürler keşfetmeyi çok seviyorum."),
                ("C'était un plaisir de faire votre connaissance.", "Sizinle tanışmak bir zevkti.")
            ],
            "B1": [
                ("À mon avis, c'est une excellente idée pour avancer.", "Bence ilerlemek için bu mükemmel bir fikir."),
                ("Je travaille actuellement sur un projet très intéressant.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Pourrions-nous discuter de ce sujet plus en détail demain ?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Bien que ce soit difficile, je continue à progresser.", "Zor olmasına rağmen ilerlemeye devam ediyorum."),
                ("Je suis convaincu que nous trouverons une solution.", "Bir çözüm bulacağımıza inanıyorum."),
                ("Pourriez-vous me donner plus de détails à ce sujet ?", "Bu konuda bana daha fazla detay verebilir misiniz?"),
                ("La pratique quotidienne est essentielle pour parler couramment.", "Akıcı konuşmak için günlük pratik şarttır."),
                ("Merci beaucoup pour votre temps et cette agréable discussion.", "Vaktiniz ve bu güzel sohbet için çok teşekkür ederim.")
            ]
        },
        "giris": ("Bonjour ! Ravi de te voir. Comment se passe ta journée ?", "Merhaba! Seni gördüğüme sevindim. Günün nasıl geçiyor?")
    },
    "🇵🇱 Lehçe": {
        "kod": "pl-PL", "ad": "Lehçe",
        "test": ("Czy mógłby Pan powiedzieć, która jest godzina i jak dojść do centrum?", "Saatin kaç olduğunu ve merkeze nasıl gidileceğini söyleyebilir misiniz?"),
        "dersler": {
            "A1": [
                ("Dzień dobry, nazywam się {isim}.", "Merhaba, benim adım {isim}."),
                ("Mieszkam w Turcji.", "Türkiye'de yaşıyorum."),
                ("Jak się dzisiaj Pan miewa?", "Bugün nasılsınız?"),
                ("Uczę się języka polskiego.", "Lehçe öğreniyorum."),
                ("Skąd Pan pochodzi?", "Nerelisiniz?"),
                ("Poproszę szklankę wody.", "Bir bardak su rica ediyorum."),
                ("Ile to kosztuje?", "Bunun fiyatı ne kadar?"),
                ("Bardzo dziękuję za pomoc.", "Yardımınız için çok teşekkür ederim.")
            ],
            "A2": [
                ("Czy mógłby Pan powtórzyć to nieco wolniej?", "Bunu biraz daha yavaş tekrar edebilir misiniz?"),
                ("Przepraszam, jak dojść na dworzec?", "Affedersiniz, istasyona nasıl gidilir?"),
                ("Chciałbym zamówić filiżankę kawy.", "Bir fincan kahve sipariş etmek istiyorum."),
                ("Dzisiaj jest naprawdę wspaniała pogoda.", "Bugün hava gerçekten harika."),
                ("Jutro rano mam ważne spotkanie.", "Yarın sabah önemli bir toplantım var."),
                ("Czy może Pan polecić dobrą restaurację?", "İyi bir restoran tavsiye edebilir misiniz?"),
                ("Bardzo interesuję się nauką języków obcych.", "Yabancı dil öğrenmekle çok ilgileniyorum."),
                ("Miło było Pana poznać.", "Sizinle tanışmak güzeldi.")
            ],
            "B1": [
                ("Moim zdaniem to jest naprawdę doskonały pomysł.", "Bence bu gerçekten harika bir fikir."),
                ("Obecnie pracuję nad bardzo interesującym projektem.", "Şu anda çok ilginç bir proje üzerinde çalışıyorum."),
                ("Czy moglibyśmy omówić ten temat dokładniej jutro?", "Bu konuyu yarın daha detaylı konuşabilir miyiz?"),
                ("Mimo że to trudne, codziennie robię postępy.", "Zor olmasına rağmen her gün ilerliyorum."),
                ("Jestem przekonany, że znajdziemy najlepsze rozwiązanie.", "En iyi çözümü bulacağımıza eminim."),
                ("Czy mógłby Pan podać więcej szczegółów na ten temat?", "Bu konuda daha fazla detay verebilir misiniz?"),
                ("Codzienna praktyka jest kluczem do płynnego mówienia.", "Günlük pratik akıcı konuşmanın anahtarıdır."),
                ("Bardzo dziękuję za poświęcony czas i miłą rozmowę.", "Ayırdığınız zaman ve güzel sohbet için çok teşekkür ederim.")
            ]
        },
        "giris": ("Cześć! Miło cię widzieć. Jak mija twój dzień?", "Selam! Seni gördüğüme sevindim. Günün nasıl geçiyor?")
    }
}


def ses_cal(metin, kod, hiz=0.9):
    t = json.dumps(metin, ensure_ascii=False)
    components.html(f'<script>window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance({t});u.lang="{kod}";u.rate={hiz};window.speechSynthesis.speak(u);</script>', height=0)


def ilerlemeyi_kaydet():
    anahtar = f"{st.session_state.isim}_{st.session_state.dil}"
    kayitlar[anahtar] = {"seviye": st.session_state.seviye, "ders": st.session_state.ders}
    kayit_sakla(kayitlar)


def parca_al(metin, etiket):
    if etiket not in metin:
        return ""
    return metin.split(etiket, 1)[1].split("|")[0].strip().strip("*").strip()


def ai_dersler_uret(anahtar, ad, seviye, adet=1):
    client = genai.Client(api_key=anahtar)
    istek = (
        f"{ad} dilinde {seviye} seviyesinde günlük hayat veya iş dünyasıyla ilgili {adet} adet özgün ve akıcı cümle üret. "
        f"Her cümleyi ayrı satıra, tam olarak şu formatta yaz: CUMLE: <{ad} cümle> | TR: <Türkçe çevirisi>. "
        "Başka açıklama, numara veya işaret ekleme."
    )
    metin = client.models.generate_content(model=MODEL, contents=istek).text or ""
    sonuc = []
    for satir in metin.splitlines():
        satir = satir.replace("*", "")
        if "CUMLE:" not in satir:
            continue
        govde = satir.split("CUMLE:", 1)[1]
        if "TR:" not in govde:
            continue
        cumle, ceviri = govde.split("TR:", 1)
        cumle = cumle.replace("|", "").strip(" <>")
        ceviri = ceviri.replace("|", "").strip(" <>")
        if cumle and ceviri:
            sonuc.append((cumle, ceviri))
    return sonuc


if st.session_state.isim and st.session_state.adim == "egitim":
    st.sidebar.success(f"👤 **{st.session_state.isim}**\n\n🌐 {st.session_state.dil} | Seviye: **{st.session_state.seviye}**")
    st.session_state.mod = st.sidebar.radio("🎯 Çalışma Modu:", ["🎯 Akıcı Telaffuz Koçu", "🗣️ Canlı Karşılıklı Sohbet"])
    st.session_state.alan = st.sidebar.selectbox(
        "📚 Uzmanlık / Meslek Alanı:",
        ["🌍 Genel Hayat & Sosyal Sohbet", "💊 Eczane & Sağlık Danışmanlığı", "🏨 Turizm & Otelcilik", "💼 İş Dünyası & Ticaret"]
    )
    if st.session_state.mod == "🗣️ Canlı Karşılıklı Sohbet":
        st.session_state.konu = st.sidebar.selectbox("📌 Sohbet Konusu:", KONULAR)
    if st.sidebar.button("🔄 Çıkış / Dil Değiştir"):
        st.session_state.adim, st.session_state.yorum, st.session_state.diyalog = "giris", "", []
        st.rerun()


if st.session_state.tr_ses:
    ses_cal(st.session_state.tr_ses, "tr-TR", 0.95)
    st.session_state.tr_ses = ""


if st.session_state.adim == "giris":
    st.title("🎓 AI Evrensel Dil Akademisi")
    isim_in = st.text_input("👤 Adınız nedir?", value=st.session_state.isim, placeholder="Örn: Remzi")
    dil_in = st.selectbox("🌐 Çalışmak istediğiniz dil:", list(DIL_VERI.keys()))

    if isim_in.strip():
        temiz_isim = isim_in.strip().capitalize()
        kayit_anahtari = f"{temiz_isim}_{dil_in}"
        if kayit_anahtari in kayitlar:
            k = kayitlar[kayit_anahtari]
            st.success(f"📂 **Kayıt bulundu!** {temiz_isim}, {dil_in} dilinde **{k['seviye']}** seviyesinde **Ders {k['ders']}** aşamasında kalmışsın.")
            c1, c2 = st.columns(2)
            if c1.button("▶️ Kaldığım Yerden Devam Et", type="primary"):
                st.session_state.isim, st.session_state.dil = temiz_isim, dil_in
                st.session_state.seviye, st.session_state.ders = k["seviye"], k["ders"]
                st.session_state.adim = "egitim"
                st.rerun()
            if c2.button("📝 Seviye Testini Yeniden Yap"):
                st.session_state.isim, st.session_state.dil = temiz_isim, dil_in
                st.session_state.tr_ses = f"Merhaba {temiz_isim}, seviye testini yeniden başlatıyoruz."
                st.session_state.adim = "test"
                st.rerun()
        else:
            if st.button("📝 Seviye Testine Başla (Zorunlu İlk Adım)", type="primary"):
                st.session_state.isim, st.session_state.dil = temiz_isim, dil_in
                st.session_state.tr_ses = f"Hoş geldin {temiz_isim}! Önce {DIL_VERI[dil_in]['ad']} seviyeni ölçmek için ekrandaki cümleyi mikrofona oku."
                st.session_state.adim = "test"
                st.rerun()


elif st.session_state.adim == "test":
    v = DIL_VERI[st.session_state.dil]
    isim, ad = st.session_state.isim, v["ad"]
    test_c, test_tr = v["test"]
    st.title(f"🎙️ {isim} — {ad} Seviye Tespit Sınavı")
    st.info(f"Seviyeni belirleyip profiline kaydetmem için lütfen bu cümleyi oku:\n\n### `{test_c}`\n\n🇹🇷 **Türkçe Anlamı:** *{test_tr}*")

    t = json.dumps(test_c, ensure_ascii=False)
    components.html(f'<button onclick="o()" style="background:#1565c0;color:#fff;border:none;padding:9px 16px;border-radius:8px;cursor:pointer;font-weight:bold;">🔊 Test Cümlesini Dinle</button><script>function o(){{window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance({t});u.lang="{v["kod"]}";u.rate=0.85;window.speechSynthesis.speak(u);}}</script>', height=45)

    if api_key:
        client = genai.Client(api_key=api_key)
        ses = st.audio_input("🎤 Mikrofona bas ve test cümlesini oku:", key=f"test_{st.session_state.sayac}")
        if ses is not None:
            talimat = f"Sen {ad} dil sınavı uzmanısın. Öğrenci '{test_c}' cümlesini okudu. Akıcı ve hatasızsa [B1], orta düzeyse [A2], çok zorlandıysa veya yanlışsa [A1] yaz ve Türkçe kısa gerekçe sun."
            with st.spinner("Seviyen analiz ediliyor ve profiline kaydediliyor..."):
                for deneme in range(3):
                    for m in [MODEL, "gemini-2.5-flash", "gemini-2.0-flash"]:
                        try:
                            res = client.models.generate_content(
                                model=m,
                                contents=[types.Part.from_bytes(data=ses_bytes, mime_type="audio/wav"), talimat]
                            )
                            metin = res.text
                            break
                        except Exception:
                            time.sleep(1.5)
                    if metin:
                        break
                if not metin:
                    st.warning("⏳ Sunucu şu an çok yoğun. 3 saniye bekleyip mikrofona tekrar basın.")
                    st.stop()

                metin = res.text or ""
                st.session_state.seviye = "B1" if "[B1]" in metin else ("A2" if "[A2]" in metin else "A1")
                st.session_state.ders = 1
                st.session_state.sayac += 1
                ilerlemeyi_kaydet()
                temiz_aciklama = metin.replace("[B1]", "").replace("[A2]", "").replace("[A1]", "").strip()
                st.session_state.yorum = f"📊 **Seviyen Belirlendi ve Kaydedildi ({st.session_state.seviye}):** {temiz_aciklama}"
                st.session_state.tr_ses = f"Tebrikler {isim}! Seviyen {st.session_state.seviye} olarak kaydedildi. Şimdi dersine başlıyoruz."
                st.session_state.adim = "egitim"
                st.rerun()
    else:
        st.warning("👈 Seviye testini başlatmak için sol menüye Gemini API anahtarını yapıştır.")


else:
    v = DIL_VERI[st.session_state.dil]
    ad, kod, isim = v["ad"], v["kod"], st.session_state.isim
    seviye = st.session_state.seviye

    if st.session_state.mod == "🎯 Akıcı Telaffuz Koçu":
        alan = st.session_state.get("alan", "🌍 Genel Hayat & Sosyal Sohbet")
        alan = st.session_state.get("alan", "🌍 Genel Hayat & Sosyal Sohbet")
        liste = v["dersler"].get(seviye) if alan == "🌍 Genel Hayat & Sosyal Sohbet" else None
        hafiza_anahtari = f"ai_liste_{ad}_{seviye}_{alan}"

        if not liste:
            if hafiza_anahtari in st.session_state:
                liste = st.session_state[hafiza_anahtari]
            else:
                if not api_key:
                    st.warning("👈 Bu seviyenin dersleri yapay zekâyla hazırlanır. Sol menüye API anahtarını yapıştır.")
                    st.stop()
                try:
                    with st.spinner(f"{seviye} seviyesi dersleri hazırlanıyor..."):
                        liste = ai_dersler_uret(api_key, ad, seviye, adet=8)
                except Exception as hata:
                    st.error(f"Dersler hazırlanamadı: {hata}")
                    st.stop()
                if not liste:
                    st.error("Dersler hazırlanamadı. Sayfayı yenileyip tekrar dene.")
                    st.stop()
                st.session_state[hafiza_anahtari] = liste
                if alan == "🌍 Genel Hayat & Sosyal Sohbet":
                    v["dersler"][seviye] = liste

        if st.session_state.ders > len(liste):
            st.session_state.ders = len(liste)
        if st.session_state.ders < 1:
            st.session_state.ders = 1

        ham_c, ham_tr = liste[st.session_state.ders - 1]
        cumle, anlam = ham_c.replace("{isim}", isim), ham_tr.replace("{isim}", isim)
        st.title(f"🎯 {isim} — {ad} ({seviye}) Ders {st.session_state.ders}/{len(liste)}")
        st.info(f"### {cumle}\n\n🇹🇷 **Türkçe Anlamı:** *{anlam}*")

        t = json.dumps(cumle, ensure_ascii=False)
        components.html(f'<button onclick="o(0.9)" style="background:#1565c0;color:#fff;border:none;padding:9px 16px;border-radius:8px;cursor:pointer;font-weight:bold;margin-right:8px;">🔊 Doğal Hızda Dinle</button><button onclick="o(0.6)" style="background:#00897b;color:#fff;border:none;padding:9px 16px;border-radius:8px;cursor:pointer;font-weight:bold;">🐢 Yavaş Dinle</button><script>function o(h){{window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance({t});u.lang="{kod}";u.rate=h;window.speechSynthesis.speak(u);}}</script>', height=48)

        if st.session_state.yorum:
            st.markdown(st.session_state.yorum)

        if api_key:
            client = genai.Client(api_key=api_key)
            ses = st.audio_input("🎤 Mikrofona bas ve cümleyi oku:", key=f"mic_{st.session_state.sayac}")
            if ses is not None:
                talimat = f"Sen {ad} telaffuz koçusun. Hedef: '{cumle}'. Ses kaydını dinle: Doğruysa [GECTI], yanlışsa [GECEMEZ] yaz. Format: SES: <Sadece Türkçe 1 cümle sesli uyarı> | EKRAN: <Detaylı Türkçe düzeltme veya övgü>"
                with st.spinner("Kontrol ediliyor..."):
                    res = client.models.generate_content(model=MODEL, contents=[types.Part.from_bytes(data=ses.read(), mime_type="audio/wav"), talimat])
                    metin = res.text or ""
                st.session_state.tr_ses = parca_al(metin, "SES:")
                ekran = metin.split("EKRAN:", 1)[1].strip() if "EKRAN:" in metin else metin.replace("[GECTI]", "").replace("[GECEMEZ]", "").strip()

                if "[GECTI]" in metin:
                    if st.session_state.ders < len(liste):
                        st.session_state.ders += 1
                        st.session_state.yorum = f"✅ **Harika! Ders {st.session_state.ders} açıldı ve kaydedildi.**\n\n{ekran}"
                    else:
                        idx = SEVIYE_SIRASI.index(seviye)
                        if idx + 1 < len(SEVIYE_SIRASI):
                            yeni = SEVIYE_SIRASI[idx + 1]
                            st.session_state.seviye, st.session_state.ders = yeni, 1
                            st.session_state.yorum = f"🏆 **Tebrikler! {seviye} bitti, {yeni} seviyesine yükseldin!**\n\n{ekran}"
                        else:
                            st.session_state.ders = 1
                            st.session_state.yorum = f"👑 **Tüm seviyeleri tamamladın! C1 derslerini baştan tekrar edebilirsin.**\n\n{ekran}"
                    ilerlemeyi_kaydet()
                else:
                    st.session_state.yorum = f"⛔ **Hata var, tekrar dene:**\n\n{ekran}"

                st.session_state.sayac += 1
                st.rerun()
        else:
            st.warning("👈 Mikrofonu kullanmak için sol menüye API anahtarını yapıştır.")

        if api_key and st.button("✨ Yapay Zeka ile Yeni Ders Cümlesi Üret"):
            try:
                with st.spinner("Yeni profesyonel ders cümlesi hazırlanıyor..."):
                    yeni = ai_dersler_uret(api_key, ad, seviye, adet=1)
            except Exception as hata:
                st.error(f"Yeni cümle üretilemedi: {hata}")
                yeni = []
            if yeni:
                liste.insert(st.session_state.ders - 1, yeni[0])
                st.session_state.yorum = ""
                st.rerun()

    else:
        st.title(f"🗣️ {isim} — Canlı {ad} Sohbet Partneri")
        st.caption(f"Seviye: **{seviye}** | Konu: **{st.session_state.konu}**")
        if len(st.session_state.diyalog) == 0:
            st.session_state.yorum = ""
            g_yabanci, g_tr = v["giris"]
            st.session_state.diyalog.append({"rol": "Partner", "metin": f"{g_yabanci}\n\n🇹🇷 *({g_tr})*"})
            st.session_state.hedef_ses = g_yabanci

        for m in st.session_state.diyalog:
            st.chat_message("assistant" if m["rol"] == "Partner" else "user").markdown(f"**{m['rol']}:** {m['metin']}")

        if st.session_state.hedef_ses:
            ses_cal(st.session_state.hedef_ses, kod, 0.9)
            st.session_state.hedef_ses = ""

        if st.session_state.yorum and "Koçun Önerisi" in st.session_state.yorum:
            st.info(st.session_state.yorum)

        if api_key:
            client = genai.Client(api_key=api_key)
            ses = st.audio_input(f"🎤 {ad} cevap ver (Mikrofona bas):", key=f"sim_{st.session_state.sayac}")
            if ses is not None:
                son_mesaj = st.session_state.diyalog[-1]["metin"]
                talimat = (
                    f"Sen {isim} ({seviye} seviyesi) ile '{st.session_state.konu}' konusunda sohbet eden bir {ad} partneri ve dil koçusun. "
                    f"Son mesajın: '{son_mesaj}'. Öğrencinin sesli cevabını dinle ve şu 5 parçayla yanıt ver: "
                    f"CEVAP: <{isim}'nin söylediği cümlenin {ad} yazılı hali> | "
                    f"KOC: <{isim}'nin cümlesini daha akıcı yapan Türkçe kısa öneri> | "
                    f"PARTNER: <{ad} olarak konuyu sürdüren doğal devam cümlesi/sorusu> | "
                    f"CEVIRI: <PARTNER cümlesinin birebir Türkçe çevirisi> | "
                    f"TR_SES: <Türkçe 1 cümle tavsiye>"
                )
                with st.spinner("Cevabın değerlendiriliyor..."):
                    res = client.models.generate_content(model=MODEL, contents=[types.Part.from_bytes(data=ses.read(), mime_type="audio/wav"), talimat])
                    metin = res.text or ""
                    cevap = parca_al(metin, "CEVAP:")
                    koc = parca_al(metin, "KOC:")
                    partner = parca_al(metin, "PARTNER:")
                    ceviri = parca_al(metin, "CEVIRI:")
                    ipucu = parca_al(metin, "TR_SES:")
                    st.session_state.diyalog.append({"rol": isim, "metin": cevap or "🎤 (ses anlaşılamadı)"})
                    st.session_state.diyalog.append({"rol": "Partner", "metin": f"{partner}\n\n🇹🇷 *({ceviri})*"})
                    st.session_state.yorum = f"💡 **Koçun Önerisi:** {koc}\n\n🇹🇷 *{ipucu}*"
                    st.session_state.hedef_ses = partner
                    st.session_state.sayac += 1
                    st.rerun()
        else:
            st.warning("👈 Sohbet için sol menüye API anahtarını yapıştır.")