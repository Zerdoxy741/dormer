"""Comparison page: the six "Dormer vs X" duels, built for every language straight from the table data.

The page is translated first, then build.py swaps the <!--duels--> and <!--s:…--> markers for the blocks below,
so prices, counts and screenshots never depend on translated segments. Screenshots of the notch, one set per
language, are in docs/compare-img/<folder>/ (taken from the home page story)."""
import html

LANGS = ["en", "fr", "de", "es", "it", "pt-br", "ru", "ja", "zh", "hi", "ar"]  # first folder of the page's path

# One line per string, in LANGS order.
S = {
    "hero_alt": ["Dormer open in the Mac notch: music and calendar", "Dormer ouvert dans la notch du Mac : musique et agenda",
                 "Dormer in der Mac-Notch: Musik und Kalender", "Dormer abierto en el notch del Mac: música y calendario",
                 "Dormer aperto nel notch del Mac: musica e calendario", "Dormer aberto no notch do Mac: música e agenda",
                 "Dormer в чёлке Mac: музыка и календарь", "Macのノッチで開いたDormer：音楽とカレンダー", "在 Mac 刘海中打开的 Dormer：音乐与日历",
                 "Mac के नॉच में खुला Dormer: संगीत और कैलेंडर", "‏Dormer مفتوح في نوتش الماك: الموسيقى والتقويم"],
    "h2": ["Dormer or {x}?", "Dormer ou {x} ?", "Dormer oder {x}?", "¿Dormer o {x}?", "Dormer o {x}?", "Dormer ou {x}?",
           "Dormer или {x}?", "Dormerと{x}、どっち？", "Dormer 还是 {x}？", "Dormer या {x}?", "‏Dormer أم {x}؟"],
    "short": [
        "In short: both play your music in the notch. {n} Dormer features aren't mentioned on {x}'s official site.",
        "En bref : les deux jouent ta musique dans la notch. {n} fonctions de Dormer ne sont pas mentionnées sur le site officiel de {x}.",
        "Kurz gesagt: Beide spielen deine Musik in der Notch. {n} Funktionen von Dormer werden auf der offiziellen Website von {x} nicht erwähnt.",
        "En resumen: las dos ponen tu música en el notch. La web oficial de {x} no menciona {n} funciones de Dormer.",
        "In breve: entrambe riproducono la tua musica nel notch. {n} funzioni di Dormer non sono citate sul sito ufficiale di {x}.",
        "Resumindo: as duas tocam sua música no notch. {n} funções do Dormer não aparecem no site oficial do {x}.",
        "Коротко: обе играют твою музыку в вырезе. На официальном сайте {x} не упоминаются некоторые функции Dormer: {n}.",
        "ひとことで言うと、どちらもノッチで音楽を再生します。Dormerの{n}個の機能は、{x}の公式サイトに記載がありません。",
        "简单说：两者都能在刘海里播放音乐。Dormer 有 {n} 项功能在 {x} 官网上没有提到。",
        "संक्षेप में: दोनों नॉच में आपका संगीत चलाते हैं। Dormer की {n} सुविधाओं का ज़िक्र {x} की आधिकारिक साइट पर नहीं है।",
        "باختصار: كلاهما يشغّل موسيقاك في النوتش. الموقع الرسمي لـ {x} لا يذكر {n} من ميزات Dormer."],
    "d_offer": ["with the code {code} until {date}", "avec le code {code} jusqu’au {date}", "mit dem Code {code} bis zum {date}",
                "con el código {code} hasta el {date}", "con il codice {code} fino al {date}", "com o código {code} até {date}",
                "с кодом {code} до {date}", "コード {code} 利用で{date}まで", "使用优惠码 {code}，截至{date}",
                "कोड {code} के साथ {date} तक", "بالرمز {code} حتى {date}"],
    "d_small": ["one-time, free version", "une fois, version gratuite", "einmalig, mit Gratisversion", "pago único, versión gratuita",
                "una tantum, versione gratuita", "pagamento único, versão grátis", "разовый платёж, есть бесплатная версия", "買い切り、無料版あり",
                "一次性购买，有免费版", "एक बार भुगतान, मुफ़्त संस्करण", "دفعة واحدة، مع نسخة مجانية"],
    "once": ["one-time", "une fois", "einmalig", "pago único", "una tantum", "pagamento único", "разовый платёж", "買い切り", "一次性购买",
             "एक बार भुगतान", "دفعة واحدة"],
    "once_month": ["one-time, or {m} a month", "une fois, ou {m} par mois", "einmalig oder {m} pro Monat", "pago único o {m} al mes",
                   "una tantum o {m} al mese", "pagamento único ou {m} por mês", "разовый платёж или {m} в месяц", "買い切り、または月額{m}",
                   "一次性购买，或每月 {m}", "एक बार भुगतान, या {m} प्रति माह", "دفعة واحدة أو {m} شهرياً"],
    "once_min": ["minimum, one-time", "au minimum, une fois", "mindestens, einmalig", "como mínimo, pago único", "minimo, una tantum",
                 "no mínimo, pagamento único", "минимум, разовый платёж", "最低価格、買い切り", "起价，一次性购买", "न्यूनतम, एक बार भुगतान", "كحد أدنى، دفعة واحدة"],
    "open": ["free, open source", "gratuit, open source", "kostenlos, Open Source", "gratis y de código abierto", "gratis, open source",
             "grátis, código aberto", "бесплатно, открытый код", "無料、オープンソース", "免费开源", "मुफ़्त, ओपन सोर्स", "مجاني ومفتوح المصدر"],
    "free": ["Free", "Gratuit", "Gratis", "Gratis", "Gratis", "Grátis", "Бесплатно", "無料", "免费", "मुफ़्त", "مجاني"],
    "st_free": ["Free version", "Version gratuite", "Gratisversion", "Versión gratuita", "Versione gratuita", "Versão grátis",
                "Бесплатная версия", "無料版", "免费版", "मुफ़्त संस्करण", "نسخة مجانية"],
    "st_trial": ["Free trial", "Essai gratuit", "Gratis testen", "Prueba gratuita", "Prova gratuita", "Teste grátis", "Пробный период",
                 "無料トライアル", "免费试用", "मुफ़्त ट्रायल", "تجربة مجانية"],
    "st_mac": ["From macOS", "À partir de macOS", "Ab macOS", "Desde macOS", "Da macOS", "A partir do macOS", "Начиная с macOS",
               "対応macOS", "最低 macOS", "macOS से", "ابتداءً من macOS"],
    "st_missing": ["Not mentioned on their site", "Pas mentionnées chez eux", "Auf ihrer Website nicht erwähnt", "No mencionadas en su web",
                   "Non citate sul loro sito", "Não citadas no site deles", "Нет на их сайте", "相手のサイトに記載なし", "对方官网未提到",
                   "उनकी साइट पर नहीं", "غير مذكورة في موقعهم"],
    "features": ["features", "fonctions", "Funktionen", "funciones", "funzioni", "funções", "функции", "機能", "项功能", "सुविधाएँ", "ميزة"],
    "yes": ["Yes", "Oui", "Ja", "Sí", "Sì", "Sim", "Да", "あり", "有", "हाँ", "نعم"],
    "days14": ["14 days", "14 jours", "14 Tage", "14 días", "14 giorni", "14 dias", "14 дней", "14日間", "14 天", "14 दिन", "14 يوماً"],
    "gal_missing": ["What {x} doesn't mention", "Ce que {x} ne mentionne pas", "Was {x} nicht erwähnt", "Lo que {x} no menciona",
                    "Cosa {x} non cita", "O que o {x} não cita", "Чего нет на сайте {x}", "{x}に記載のない機能", "{x} 没有提到的功能",
                    "{x} जिनका ज़िक्र नहीं करता", "ما لا يذكره {x}"],
    "gal_both": ["What both do", "Ce que les deux font", "Was beide können", "Lo que hacen las dos", "Cosa fanno entrambe", "O que as duas fazem",
                 "Что умеют обе", "どちらにもある機能", "两者都有的功能", "जो दोनों करते हैं", "ما يفعله كلاهما"],
    "see_all": ["See all {n}", "Voir les {n}", "Alle {n} ansehen", "Ver las {n}", "Vedi tutte le {n}", "Ver todas as {n}", "Показать все ({n})",
                "{n}件すべて見る", "查看全部 {n} 项", "सभी {n} देखें", "عرض الكل ({n})"],
    "pick_h": ["Which one to pick?", "Lequel choisir ?", "Welche passt zu dir?", "¿Cuál elegir?", "Quale scegliere?", "Qual escolher?",
               "Что выбрать?", "どちらを選ぶ？", "怎么选？", "कौन सा चुनें?", "أيهما تختار؟"],
    "pick": ["Pick {x} if", "Prends {x} si", "Nimm {x}, wenn", "Elige {x} si", "Scegli {x} se", "Escolha o {x} se", "Бери {x}, если",
             "{x}がおすすめな人", "这些情况选 {x}", "{x} चुनें अगर", "اختر {x} إذا"],
    "p_free": ["you want a free version to start with", "tu veux commencer avec une version gratuite", "du mit einer Gratisversion starten willst",
               "quieres empezar con una versión gratuita", "vuoi iniziare con una versione gratuita", "você quer começar com uma versão grátis",
               "хочешь начать с бесплатной версии", "まず無料版から使いたい", "想先从免费版开始", "आप मुफ़्त संस्करण से शुरू करना चाहते हैं", "تريد البدء بنسخة مجانية"],
    "p_scores": ["you want live sports scores in the notch", "tu veux les scores en direct dans la notch", "du Live-Ergebnisse in der Notch willst",
                 "quieres marcadores en directo en el notch", "vuoi i punteggi in diretta nel notch", "você quer placares ao vivo no notch",
                 "нужен счёт матчей прямо в вырезе", "ノッチで試合速報を見たい", "想在刘海里看实时比分", "आप नॉच में लाइव स्कोर चाहते हैं", "تريد النتائج المباشرة في النوتش"],
    "p_tools": ["you want ⌥Tab, 2FA codes and disk cleanup", "tu veux ⌥Tab, les codes 2FA et le ménage du disque", "du ⌥Tab, 2FA-Codes und Aufräumen willst",
                "quieres ⌥Tab, códigos 2FA y limpieza de disco", "vuoi ⌥Tab, codici 2FA e pulizia del disco", "você quer ⌥Tab, códigos 2FA e limpeza do disco",
                "нужны ⌥Tab, коды 2FA и очистка диска", "⌥Tab、2FAコード、ディスク掃除が欲しい", "想要 ⌥Tab、2FA 验证码和磁盘清理",
                "आप ⌥Tab, 2FA कोड और डिस्क सफ़ाई चाहते हैं", "تريد ⌥Tab ورموز 2FA وتنظيف القرص"],
    "p_lock": ["you want more widgets on the lock screen", "tu veux plus de widgets sur l'écran verrouillé", "du mehr Widgets auf dem Sperrbildschirm willst",
               "quieres más widgets en la pantalla bloqueada", "vuoi più widget sulla schermata di blocco", "você quer mais widgets na tela bloqueada",
               "нужно больше виджетов на экране блокировки", "ロック画面のウィジェットをもっと使いたい", "想在锁定屏幕上放更多小组件",
               "आप लॉक स्क्रीन पर ज़्यादा विजेट चाहते हैं", "تريد أدوات أكثر على شاشة القفل"],
    "p_month": ["you'd rather pay monthly", "tu préfères payer au mois", "du lieber monatlich zahlst", "prefieres pagar por meses",
                "preferisci pagare al mese", "você prefere pagar por mês", "удобнее платить помесячно", "月払いがいい", "更愿意按月付费",
                "आप महीने के हिसाब से देना पसंद करते हैं", "تفضّل الدفع شهرياً"],
    "p_enough": ["its features are enough for you", "ses fonctions te suffisent", "dir ihre Funktionen reichen", "con sus funciones te basta",
                 "le sue funzioni ti bastano", "as funções dele bastam para você", "её функций тебе хватает", "その機能で十分", "它的功能已经够用",
                 "इसकी सुविधाएँ आपके लिए काफ़ी हैं", "ميزاته تكفيك"],
    "p_oss": ["you want a free, open source app", "tu veux une app gratuite et open source", "du eine kostenlose Open-Source-App willst",
              "quieres una app gratis y de código abierto", "vuoi un'app gratis e open source", "você quer um app grátis e de código aberto",
              "нужно бесплатное приложение с открытым кодом", "無料のオープンソースアプリがいい", "想要免费开源的 app",
              "आप मुफ़्त और ओपन सोर्स ऐप चाहते हैं", "تريد تطبيقاً مجانياً ومفتوح المصدر"],
    "f_table": ["The full table of all 7 apps", "Le tableau complet des 7 apps", "Die ganze Tabelle aller 7 Apps", "La tabla completa de las 7 apps",
                "La tabella completa delle 7 app", "A tabela completa dos 7 apps", "Полная таблица всех 7 приложений", "7アプリの比較表（全項目）",
                "7 款应用的完整对比表", "सभी 7 ऐप की पूरी तालिका", "الجدول الكامل للتطبيقات السبعة"],
    "f_sources": ["Sources and check date", "Sources et date des vérifications", "Quellen und Stand der Prüfung", "Fuentes y fecha de la comprobación",
                  "Fonti e data della verifica", "Fontes e data da verificação", "Источники и дата проверки", "出典と確認日", "来源与核对日期",
                  "स्रोत और जाँच की तारीख़", "المصادر وتاريخ التحقق"],
}

HOME = ["Home", "Accueil", "Startseite", "Inicio", "Home", "Início", "Главная", "ホーム", "首页", "होम", "الرئيسية"]
CMP = ["Compare", "Comparatif", "Vergleich", "Comparativa", "Confronto", "Comparativo", "Сравнение", "比較", "对比", "तुलना", "مقارنة"]
ROOF = '<span class="rf"><img src="/roof.png" alt="" width="560" height="84"><img src="/roof-lit.png" alt="" width="560" height="84"></span>'


def crumb(lang: str, home: str) -> str:
    i = LANGS.index(lang)
    return f'<p class="crumb"><a href="{home}">{e(HOME[i])}</a> › <span>{e(CMP[i])}</span></p>'


# Feature cards: MATRIX key → (screenshot, title, one sentence), each in LANGS order.
CARDS = {
    "scores": (19, ["Live scores", "Scores en direct", "Live-Ergebnisse", "Marcadores en directo", "Punteggi in diretta", "Placares ao vivo",
                    "Счёт в прямом эфире", "ライブスコア", "实时比分", "लाइव स्कोर", "النتائج المباشرة"],
               ["The match in the notch, with what happened and the standings.", "Le match dans la notch, avec les faits de jeu et le classement.",
                "Das Spiel in der Notch, mit Ereignissen und Tabelle.", "El partido en el notch, con las jugadas y la clasificación.",
                "La partita nel notch, con gli eventi e la classifica.", "O jogo no notch, com os lances e a classificação.",
                "Матч в вырезе: события и турнирная таблица.", "試合の展開と順位表をノッチで。", "比赛就在刘海里，还有场上事件和积分榜。",
                "मैच नॉच में, घटनाओं और अंक तालिका के साथ।", "المباراة في النوتش، مع أحداثها والترتيب."]),
    "twofa": (7, ["2FA codes", "Codes 2FA", "2FA-Codes", "Códigos 2FA", "Codici 2FA", "Códigos 2FA", "Коды 2FA", "2FAコード", "2FA 验证码", "2FA कोड", "رموز 2FA"],
              ["Your two-factor codes, encrypted on your Mac.", "Tes codes à deux facteurs, chiffrés sur ton Mac.", "Deine Zwei-Faktor-Codes, verschlüsselt auf deinem Mac.",
               "Tus códigos de dos factores, cifrados en tu Mac.", "I tuoi codici a due fattori, cifrati sul Mac.", "Seus códigos de dois fatores, criptografados no Mac.",
               "Твои коды двухфакторной защиты, зашифрованы на Mac.", "二要素認証コードは暗号化してMacに保存。", "你的双重验证码，在 Mac 上加密保存。",
               "आपके टू-फ़ैक्टर कोड, आपके Mac पर एन्क्रिप्टेड।", "رموز التحقق بخطوتين، مشفّرة على جهاز Mac."]),
    "switcher": (16, ["Window switcher", "Sélecteur de fenêtres", "Fensterwechsler", "Selector de ventanas", "Selettore finestre", "Alternador de janelas",
                      "Переключатель окон", "ウインドウスイッチャー", "窗口切换器", "विंडो स्विचर", "مبدّل النوافذ"],
                 ["Hold ⌥Tab and pick your window in the notch.", "Maintiens ⌥Tab et choisis ta fenêtre dans la notch.", "Halte ⌥Tab und wähle dein Fenster in der Notch.",
                  "Mantén ⌥Tab y elige tu ventana en el notch.", "Tieni premuto ⌥Tab e scegli la finestra nel notch.", "Segure ⌥Tab e escolha a janela no notch.",
                  "Удерживай ⌥Tab и выбирай окно в вырезе.", "⌥Tabを押したまま、ノッチでウインドウを選ぶ。", "按住 ⌥Tab，在刘海里选窗口。",
                  "⌥Tab दबाए रखें और नॉच में विंडो चुनें।", "اضغط مطولاً على ⌥Tab واختر نافذتك في النوتش."]),
    "palette": (8, ["Command palette", "Palette de commandes", "Befehlspalette", "Paleta de comandos", "Palette dei comandi", "Paleta de comandos",
                    "Палитра команд", "コマンドパレット", "命令面板", "कमांड पैलेट", "لوحة الأوامر"],
                ["Press ⌃⌥Space, then type what you're looking for.", "⌃⌥Espace, puis tape ce que tu cherches.", "⌃⌥Leertaste, dann tippe, was du suchst.",
                 "⌃⌥Espacio y escribe lo que buscas.", "⌃⌥Spazio, poi scrivi quello che cerchi.", "⌃⌥Espaço e digite o que procura.",
                 "⌃⌥Пробел — и набери, что ищешь.", "⌃⌥スペースを押して、探すものを入力。", "按 ⌃⌥空格，输入你要找的内容。", "⌃⌥Space दबाएँ और जो चाहिए वह लिखें।", "اضغط ⌃⌥Space ثم اكتب ما تبحث عنه."]),
    "calls": (11, ["Calls", "Appels", "Anrufe", "Llamadas", "Chiamate", "Chamadas", "Звонки", "通話", "通话", "कॉल", "المكالمات"],
              ["Answer or decline without reaching for your phone.", "Décroche ou refuse sans chercher ton téléphone.", "Annehmen oder ablehnen, ohne zum Handy zu greifen.",
               "Contesta o rechaza sin buscar el teléfono.", "Rispondi o rifiuta senza cercare il telefono.", "Atenda ou recuse sem procurar o celular.",
               "Прими или отклони, не ища телефон.", "スマホを探さず、応答も拒否も。", "不用找手机就能接听或拒接。", "फ़ोन ढूँढे बिना उठाएँ या काटें।", "أجب أو ارفض دون البحث عن هاتفك."]),
    "cleanup": (20, ["Cleanup", "Ménage du disque", "Aufräumen", "Limpieza del disco", "Pulizia del disco", "Limpeza do disco", "Очистка диска",
                     "ディスク掃除", "磁盘清理", "डिस्क सफ़ाई", "تنظيف القرص"],
                ["Find large files. Nothing goes without your OK.", "Trouve les gros fichiers. Rien ne part sans ton accord.", "Finde große Dateien. Nichts wird ohne dein OK gelöscht.",
                 "Encuentra los archivos grandes. Nada se borra sin tu permiso.", "Trova i file grandi. Nulla va via senza il tuo ok.", "Ache arquivos grandes. Nada sai sem o seu ok.",
                 "Находит большие файлы. Без твоего согласия ничего не удаляется.", "大きなファイルを発見。確認なしには消しません。", "找出大文件。没有你的同意不会删除。",
                 "बड़ी फ़ाइलें ढूँढें। आपकी सहमति के बिना कुछ नहीं हटता।", "اعثر على الملفات الكبيرة. لا يُحذف شيء دون موافقتك."]),
    "calc": (10, ["Calculator", "Calculatrice", "Rechner", "Calculadora", "Calcolatrice", "Calculadora", "Калькулятор", "計算機", "计算器", "कैलकुलेटर", "الحاسبة"],
             ["Sums, units and currencies, with a tape of results.", "Calculs, unités et devises, avec un ruban des résultats.", "Rechnen, Einheiten und Währungen, mit Verlauf.",
              "Cuentas, unidades y divisas, con un historial.", "Calcoli, unità e valute, con lo storico.", "Contas, unidades e moedas, com histórico.",
              "Расчёты, единицы и валюты с лентой результатов.", "計算、単位、通貨の換算。結果は一覧に残る。", "计算、单位和货币换算，结果都有记录。",
              "हिसाब, इकाइयाँ और मुद्राएँ, नतीजों की सूची के साथ।", "حسابات ووحدات وعملات، مع سجل للنتائج."]),
    "mixvol": (18, ["A volume for each app", "Un volume par app", "Lautstärke pro App", "Un volumen por app", "Un volume per app", "Um volume por app",
                    "Громкость для каждого приложения", "アプリごとの音量", "每个应用单独音量", "हर ऐप का अपना वॉल्यूम", "صوت لكل تطبيق"],
               ["Turn one app down and keep the music up.", "Baisse une app et garde la musique.", "Eine App leiser, die Musik bleibt laut.",
                "Baja una app y deja la música.", "Abbassa un'app e lascia la musica.", "Abaixe um app e mantenha a música.",
                "Сделай одно приложение тише, а музыку оставь.", "音楽はそのまま、特定のアプリだけ小さく。", "调低某个应用，音乐照样响。",
                "एक ऐप धीमा करें, संगीत वैसा ही रहे।", "اخفض صوت تطبيق وأبقِ الموسيقى."]),
    "reply": (6, ["Reply to messages", "Répondre aux messages", "Nachrichten beantworten", "Responder mensajes", "Rispondere ai messaggi", "Responder mensagens",
                  "Ответы на сообщения", "メッセージに返信", "回复消息", "संदेशों का जवाब", "الرد على الرسائل"],
              ["Type your answer right in the notch.", "Tape ta réponse directement dans la notch.", "Tippe deine Antwort direkt in der Notch.",
               "Escribe tu respuesta en el notch.", "Scrivi la risposta direttamente nel notch.", "Digite a resposta direto no notch.",
               "Набери ответ прямо в вырезе.", "ノッチでそのまま返信を入力。", "直接在刘海里打字回复。", "जवाब सीधे नॉच में लिखें।", "اكتب ردك مباشرة في النوتش."]),
    "aiscreen": (12, ["An AI that sees your screen", "Une IA qui voit ton écran", "KI, die deinen Bildschirm sieht", "Una IA que ve tu pantalla",
                      "Un'IA che vede lo schermo", "Uma IA que vê sua tela", "ИИ, который видит экран", "画面を見るAI", "能看屏幕的 AI",
                      "आपकी स्क्रीन देखने वाला AI", "ذكاء اصطناعي يرى شاشتك"],
                 ["Ask Claude or ChatGPT from the notch, with a screenshot.", "Demande à Claude ou ChatGPT depuis la notch, avec une capture.",
                  "Frag Claude oder ChatGPT aus der Notch, mit Screenshot.", "Pregunta a Claude o ChatGPT desde el notch, con una captura.",
                  "Chiedi a Claude o ChatGPT dal notch, con uno screenshot.", "Pergunte ao Claude ou ChatGPT pelo notch, com uma captura.",
                  "Спроси Claude или ChatGPT из выреза, приложив снимок.", "スクリーンショット付きでノッチからClaudeやChatGPTに質問。",
                  "在刘海里向 Claude 或 ChatGPT 提问，可附截图。", "नॉच से स्क्रीनशॉट के साथ Claude या ChatGPT से पूछें।", "اسأل Claude أو ChatGPT من النوتش مع لقطة شاشة."]),
    "music": (2, ["Music", "Musique", "Musik", "Música", "Musica", "Música", "Музыка", "音楽", "音乐", "संगीत", "الموسيقى"],
              ["Artwork, controls and the time bar.", "Pochette, lecture et barre de temps.", "Cover, Steuerung und Zeitleiste.", "Portada, controles y barra de tiempo.",
               "Copertina, comandi e barra del tempo.", "Capa, controles e barra de tempo.", "Обложка, управление и полоса времени.", "ジャケット、再生操作、再生バー。",
               "封面、播放控制和进度条。", "कवर, कंट्रोल और समय पट्टी।", "الغلاف وأزرار التشغيل وشريط الوقت."]),
    "shelf": (15, ["Shelf and AirDrop", "Étagère et AirDrop", "Ablage und AirDrop", "Estante y AirDrop", "Ripiano e AirDrop", "Prateleira e AirDrop",
                   "Полка и AirDrop", "シェルフとAirDrop", "暂存架和隔空投送", "शेल्फ़ और AirDrop", "الرف وAirDrop"],
              ["Drop a file, pick it up later.", "Pose un fichier, reprends-le plus tard.", "Datei ablegen, später wieder holen.", "Deja un archivo y recógelo después.",
               "Lascia un file e riprendilo dopo.", "Solte um arquivo e pegue depois.", "Положи файл и забери позже.", "ファイルを置いて、あとで取り出す。",
               "先放下文件，稍后再取。", "फ़ाइल रखें, बाद में उठाएँ।", "ضع ملفاً وخذه لاحقاً."]),
    "clip": (9, ["Clipboard", "Presse-papiers", "Zwischenablage", "Portapapeles", "Appunti", "Área de transferência", "Буфер обмена",
                 "クリップボード", "剪贴板", "क्लिपबोर्ड", "الحافظة"],
             ["What you copied, as cards.", "Ce que tu as copié, en cartes.", "Alles Kopierte als Karten.", "Lo que copiaste, en tarjetas.",
              "Quello che hai copiato, in schede.", "O que você copiou, em cartões.", "Всё скопированное — карточками.", "コピーしたものをカードで。",
              "复制过的内容以卡片显示。", "कॉपी की हुई चीज़ें, कार्ड में।", "ما نسخته، في بطاقات."]),
    "notifs": (5, ["Notifications", "Notifications", "Mitteilungen", "Notificaciones", "Notifiche", "Notificações", "Уведомления", "通知", "通知", "सूचनाएँ", "الإشعارات"],
               ["Alerts show up in the notch.", "Les alertes s'affichent dans la notch.", "Hinweise erscheinen in der Notch.", "Los avisos aparecen en el notch.",
                "Gli avvisi compaiono nel notch.", "Os avisos aparecem no notch.", "Оповещения появляются в вырезе.", "お知らせはノッチに表示。",
                "提醒显示在刘海里。", "अलर्ट नॉच में दिखते हैं।", "تظهر التنبيهات في النوتش."]),
}
MISSING_ORDER = ["scores", "twofa", "switcher", "palette", "calls", "cleanup", "calc", "mixvol", "reply", "aiscreen"]
BOTH_ORDER = ["music", "shelf", "clip", "notifs"]


def slug(app: str) -> str:
    return app.lower().replace(" ", "-")


def e(s: str) -> str:
    return html.escape(s, quote=True)


def offer_price(lang: str, *, offer, prices, money, date, plain: str) -> str:
    """Dormer's price while the launch code runs: regular price struck through, price with the code, the code and its end.
    The plain price is kept hidden; the page swaps back to it by itself after 'until' (OFFER_JS)."""
    mlang = "fr" if lang in ("fr", "de", "es", "it", "pt-br", "ru") else "en"
    was = money(prices["Dormer"]["lifetime"], offer["currency"], mlang)
    now = money(offer["amount"], offer["currency"], mlang)
    note = e(S["d_offer"][LANGS.index(lang)].format(code=offer["code"], date=date))
    return (f'<span class="promo" data-until="{e(offer["until"])}"><del>{was}</del> <ins>{now}</ins>'
            f'<span class="pnote">{note}</span></span><span class="plain" hidden>{plain}</span>')


OFFER_JS = ("<script>document.querySelectorAll('.promo').forEach(function(p){"
            "if(Date.now()>Date.parse(p.dataset.until+'T23:59:59')){p.nextElementSibling.hidden=false;p.remove()}})</script>")


def build(lang: str, *, apps, matrix, prices, money, row_labels, offer=None, date="") -> dict:
    """{marker: HTML} for one language. row_labels: {key: label} in this language, as written in the table."""
    i = LANGS.index(lang)

    def s(key, **kw):
        return e(S[key][i].format(**kw))

    rows = {k: v for g, rs in matrix for k, v in rs}
    feats = [k for g, rs in matrix if g != "price" for k, _ in rs]
    has = lambda k, a: rows[k][a] not in (False, "—")
    mlang = "fr" if lang in ("fr", "de", "es", "it", "pt-br", "ru") else "en"  # "19 $" or "$19"
    shot = lambda n: f"/compare-img/{lang}/{n:02d}.webp"

    def card(k):
        n, title, text = CARDS[k]
        return (f'<div class="f"><div class="pic"><img src="{shot(n)}" alt="{e(title[i])}" loading="lazy" decoding="async"></div>'
                f'<h3>{e(title[i])}</h3><p>{e(text[i])}</p></div>')

    def price(app):
        p = prices[app]
        if "lifetime" not in p:
            return s("free"), s("open")
        big = money(p["lifetime"], p["currency"], mlang)
        if p.get("minimum"):
            return big + "+", s("once_min")
        if p.get("monthly"):
            return big, s("once_month", m=money(p["monthly"], p["currency"], mlang))
        return big, s("once")

    def fact(key, a):
        v = rows[key][a]
        if v is False or v == "—":
            return "—"
        if v is True or v == "yes":
            return s("yes")
        return s("days14") if v == "14 d" else e(v.removesuffix("+"))

    dprice = money(prices["Dormer"]["lifetime"], "USD", mlang)  # same figure in EUR and USD on Polar
    if offer:
        dprice = offer_price(lang, offer=offer, prices=prices, money=money, date=date, plain=dprice)
    chips, duels = "", ""
    for a, x in enumerate(apps[1:], 1):
        sid, logo = slug(x), f"/compare-img/logos/{slug(x)}.webp"
        chips += f'<a href="#vs-{sid}"><img src="{logo}" alt="" width="22" height="22">{e(x)}</a>'
        missing = [k for k in feats if has(k, 0) and not has(k, a)]
        both = [k for k in feats if has(k, 0) and has(k, a)]
        big, small = price(x)
        cards_m = [k for k in MISSING_ORDER if k in missing][:6]
        cards_b = [k for k in BOTH_ORDER if k in both][:3]
        rest = lambda keys, shown: "".join(f"<li>{e(row_labels[k])}</li>" for k in keys if k not in shown)

        def more(keys, shown):
            return (f'<details class="more"><summary>{s("see_all", n=len(keys))}</summary><ul>{rest(keys, [])}</ul></details>')

        stats = "".join(
            f'<div class="stat"><small>{s(label)}</small><b>{fact(key, 0)}</b><span><bdi>{e(x)}</bdi> : {fact(key, a)}</span></div>'
            if lang == "fr" else
            f'<div class="stat"><small>{s(label)}</small><b>{fact(key, 0)}</b><span><bdi>{e(x)}</bdi>: {fact(key, a)}</span></div>'
            for key, label in (("free", "st_free"), ("trial", "st_trial"), ("macos", "st_mac")))
        stats += f'<div class="stat"><small>{s("st_missing")}</small><b>{len(missing)}</b><span>{s("features")}</span></div>'

        free_other = has("free", a)
        for_dormer = ([] if free_other else ["p_free"]) + ["p_scores", "p_tools"]
        if free_other:  # Boring Notch, Atoll
            for_other = ["p_oss"] + (["p_lock"] if has("lock", a) else ["p_enough"])
        elif prices[x].get("monthly"):
            for_other = ["p_month", "p_lock"] if has("lock", a) else ["p_month", "p_enough"]
        else:
            for_other = ["p_lock", "p_enough"] if has("lock", a) else ["p_enough"]
        li = lambda keys: "".join(f"<li>{s(k)}</li>" for k in keys)

        duels += f"""<section class="duel" id="vs-{sid}">
<h2 class="vs-h">{s("h2", x=x)}</h2>
<p class="short">{s("short", x=x, n=len(missing))}</p>
<div class="vs"><div class="side us">{ROOF}<h3>Dormer</h3><div class="p">{dprice}</div><small>{s("d_small")}</small></div><div class="vsm" aria-hidden="true">vs</div>
<div class="side"><img class="logo" src="{logo}" alt="{e(x)}" width="72" height="72" loading="lazy"><h3>{e(x)}</h3><div class="p">{big}</div><small>{small}</small></div></div>
<div class="screen"><img src="{shot(3)}" alt="{s("hero_alt")}" width="960" height="369" loading="lazy" decoding="async"></div>
<div class="stats">{stats}</div>
<h3 class="gh">{s("gal_missing", x=x)}</h3>
<div class="gal">{"".join(card(k) for k in cards_m)}</div>
{more(missing, cards_m)}
<h3 class="gh">{s("gal_both")}</h3>
<div class="gal">{"".join(card(k) for k in cards_b)}</div>
{more(both, cards_b)}
<h3 class="gh">{s("pick_h")}</h3>
<div class="pk"><div><h4>{s("pick", x="Dormer")}</h4><ul>{li(for_dormer)}</ul></div><div><h4>{s("pick", x=x)}</h4><ul>{li(for_other)}</ul></div></div>
</section>
"""
    return {"<!--duels-->": f'<div class="chips">{chips}</div>\n{duels}',
            "<!--roof-->": ROOF, "<!--s:table-->": s("f_table"), "<!--s:sources-->": s("f_sources")}
