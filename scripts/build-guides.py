#!/usr/bin/env python3
"""Lexote rehber sayfalarını (rehber/ ve en/guides/) üretir.

Rehber bir blog değildir: her sayfa tek bir soruyu, örnek tarihleri ve
uygulamanın aynı girdide gösterdiği sonucu anlatır. Kart metinleri uygulamanın
kendi metinleridir (constants/strings*.ts) ve tarihler uygulamanın süre
motoruyla (services/deadline/statutory.ts) hesaplanmıştır.

Mevzuat kontrolü: mevzuat.gov.tr metinleri, 19 Aralık 2026.
Ana sayfanın altbilgisi ve indirme bölümü index.html / en/index.html'den
alınır; önce scripts/build-i18n.py çalıştırılmalıdır.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://lexote.com.tr'
CHECKED = '2026-12-19'
CSS = '/styles.css?v=20261221-1'
GUIDE_CSS = '/guide.css?v=20261219-1'

HMK = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6100.pdf'
IYUK = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.5.2577.pdf'
CMK = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.5.5271.pdf'
IS_K = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.5.4857.pdf'
TATIL = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.5.2429.pdf'
TEBLIGAT = 'https://www.mevzuat.gov.tr/MevzuatMetin/1.3.7201.pdf'
E_YON = 'https://higm.adalet.gov.tr/Resimler/SayfaDokuman/1792019103657elektroniktebligatyonetmeligi.pdf'

UI = {
    'tr': {
        'dir': 'rehber', 'home': '/', 'eyebrow': 'Lexote rehberi', 'more': 'Diğer rehberler',
        'all': 'Tüm rehberler', 'peek': 'Süre Ekle', 'checked': 'Mevzuat kontrolü: 19 Aralık 2026.',
        'sources': 'Kaynaklar', 'download': 'İndirin', 'home_label': 'Lexote ana sayfa',
        'scope': 'Bu sayfa Lexote’nin hesaplamasını açıklar; hukuki görüş veya bir işlemin süresinde olduğuna dair güvence değildir. Somut dosyada güncel mevzuatı ve özel hükümleri kontrol edin.',
        'index_title': 'Lexote rehberi',
        'index_h1': 'Süreler Lexote’de <em>nasıl hesaplanır?</em>',
        'index_lead': 'Her sayfa tek bir soruyu, örnek tarihleri ve uygulamada gördüğünüz sonucu gösterir.',
        'index_desc': 'Lexote’nin süre hesabını örnek tarihler ve kaynaklarla açıklayan kısa rehberler.',
    },
    'en': {
        'dir': 'en/guides', 'home': '/en/', 'eyebrow': 'Lexote guide', 'more': 'More guides',
        'all': 'All guides', 'peek': 'Add Duration', 'checked': 'Legislation checked: 19 December 2026. Linked official texts are in Turkish.',
        'sources': 'Sources', 'download': 'Download', 'home_label': 'Lexote home',
        'scope': 'This page explains how Lexote calculates. It is not legal advice or a guarantee that a filing is timely. Check current legislation and any special rules for your case.',
        'index_title': 'Lexote guides',
        'index_h1': 'How Lexote <em>calculates deadlines.</em>',
        'index_lead': 'Each page answers one question with example dates and the result you see in the app.',
        'index_desc': 'Short guides explaining Lexote’s deadline calculation with example dates and sources.',
    },
}

# Sıra: en sık sorulandan özel duruma.
GUIDES = [
    {
        'tr_slug': 'tatil-son-gun.html', 'en_slug': 'holiday-last-day.html',
        'tr': {
            'tag': 'Tatil', 'title': 'Son gün bayrama denk gelirse?',
            'lead': 'Tatiller süreye dâhildir; yalnızca son gün tatile rastlarsa süre ilk iş gününe geçer. Lexote iki tarihi ayrı gösterir.',
            'card': 'Takvim karşılığı ve ilk iş günü, 2026 Ramazan Bayramı örneğiyle.',
            'peek': {
                'fields': [('Tebliğ tarihi', '12 Mart 2026')],
                'chips': ['1 Hafta', '10 Gün', '15 Gün'], 'on': '10 Gün',
                'label': 'Kaydedilecek tarih (10 Gün):', 'date': '22 Mart 2026, Pazar',
                'notes': [('Bilgi: 22 Mart Pazar iş günü değil; iş günü kuralı uygulandığında alternatif tarih 23 Mart Pazartesi.', '')],
                'caption': 'Hesaplama açıklamalarında görünen bilgi satırı.',
            },
            'body': f'''<p>Resmî tatil günleri süreye dâhildir. Yalnızca son gün resmî tatile rastlarsa süre, tatili izleyen ilk iş günü biter (HMK m.93; İYUK m.8/2’de aynı kural).</p>
<h2>Örnek: 2026 Ramazan Bayramı</h2>
<ol>
<li><strong>Tebliğ:</strong> 12 Mart 2026, Perşembe.</li>
<li><strong>10 günlük sürenin takvim karşılığı:</strong> 22 Mart 2026, Pazar. Bayramın son günü.</li>
<li><strong>Tatil kuralıyla son gün:</strong> 23 Mart 2026, Pazartesi.</li>
</ol>
<p>Aradaki bayram günleri süreyi uzatmaz; yalnızca son gün kayar.</p>
<h2>Lexote’de</h2>
<p>Kaydedilen tarih takvim karşılığıdır: 22 Mart. İlk iş günü, “Hesaplama açıklamaları” içinde bilgi olarak yazılır. Hatırlatmalar kaydedilen tarihe göre kurulur; farklı bir gün istiyorsanız son günü takvimden seçin.</p>
<p>Tatil takvimi sabit resmî tatilleri ve 2025–2035 yıllarının dinî bayramlarını içerir. Bu aralığın dışındaki tarihlerde Lexote uyarı gösterir.</p>
<h2>Arefe yarım gündür</h2>
<p>Arefe günü saat 13.00’ten itibaren tatildir (2429 sayılı Kanun m.2). Lexote arefeyi tam gün tatil saymaz: 12 Mart’a 7 gün eklendiğinde son gün, Ramazan Bayramı arefesi olan 19 Mart olarak kalır. Yarım gün tatillerini ve işlem saatlerini ayrıca kontrol edin.</p>''',
            'sources': [(HMK, '6100 sayılı HMK m.92–93'), (IYUK, '2577 sayılı İYUK m.8'), (TATIL, '2429 sayılı Kanun m.2')],
        },
        'en': {
            'tag': 'Holidays', 'title': 'What if the last day falls on a holiday?',
            'lead': 'Holidays count towards a period; only a last day falling on a holiday moves to the next working day. Lexote shows both dates.',
            'card': 'The calendar date and the next working day, using the 2026 Ramadan Feast.',
            'peek': {
                'fields': [('Service date', 'March 12, 2026')],
                'chips': ['1 week', '10 days', '15 days'], 'on': '10 days',
                'label': 'Date to save (10 days):', 'date': 'Sunday, March 22, 2026',
                'notes': [('For reference: Sunday, March 22 is not a working day. Applying the working-day rule gives an alternative date of Monday, March 23.', '')],
                'caption': 'The note shown under Calculation details.',
            },
            'body': f'''<p>Public holidays count towards a period. Only when the last day falls on a public holiday does the period end on the next working day (Code of Civil Procedure, HMK Article 93; the same rule appears in Administrative Procedure Law, İYUK Article 8(2)).</p>
<h2>Example: Ramadan Feast 2026</h2>
<ol>
<li><strong>Service:</strong> Thursday, 12 March 2026.</li>
<li><strong>Calendar result of a 10-day period:</strong> Sunday, 22 March 2026, the last day of the feast.</li>
<li><strong>Last day under the holiday rule:</strong> Monday, 23 March 2026.</li>
</ol>
<p>Holidays within the period do not extend it; only the last day moves.</p>
<h2>In Lexote</h2>
<p>The saved date is the calendar result: 22 March. The next working day is shown for reference under “Calculation details”. Reminders follow the saved date; to use a different day, pick the last day from the calendar.</p>
<p>The holiday calendar covers fixed public holidays and religious holidays for 2025–2035. Lexote shows a warning for dates outside that range.</p>
<h2>Holiday eves are half days</h2>
<p>A religious holiday starts at 13:00 on its eve (Law No. 2429, Article 2). Lexote does not treat the eve as a full holiday: adding 7 days to 12 March gives 19 March, the eve of the Ramadan Feast, and the date stays there. Check half-day holidays and filing hours separately.</p>''',
            'sources': [(HMK, 'Law No. 6100 (HMK), Articles 92–93'), (IYUK, 'Law No. 2577 (İYUK), Article 8'), (TATIL, 'Law No. 2429, Article 2')],
        },
    },
    {
        'tr_slug': 'bir-ay-30-gun.html', 'en_slug': 'one-month-30-days.html',
        'tr': {
            'tag': 'Süre birimi', 'title': 'Bir ay ile 30 gün neden aynı değildir?',
            'lead': 'Ay olarak verilen süre takvim ayıyla, gün olarak verilen süre gün sayısıyla hesaplanır. Lexote ikisini ayrı seçenek olarak sunar.',
            'card': 'Takvim ayı ile gün sayısı aynı başlangıçta farklı son gün verir.',
            'peek': {
                'fields': [('Tebliğ tarihi', '15 Ocak 2026')],
                'chips': ['1 Ay', '30 Gün', '60 Gün'], 'on': '1 Ay',
                'label': 'Kaydedilecek tarih (1 Ay):', 'date': '15 Şubat 2026, Pazar',
                'notes': [('Bilgi: 15 Şubat Pazar iş günü değil; iş günü kuralı uygulandığında alternatif tarih 16 Şubat Pazartesi.', '')],
                'caption': '“1 Ay” ve “30 Gün” ayrı seçeneklerdir.',
            },
            'body': '''<p>Gün olarak belirlenen sürelerde tebliğ günü sayılmaz. Hafta, ay veya yıl olarak belirlenen süreler ise son hafta, ay veya yılda başladığı güne karşılık gelen günde biter; o gün yoksa ayın son günü esas alınır (HMK m.92).</p>
<h2>Aynı başlangıç, farklı son gün</h2>
<div class="table-wrap"><table>
<thead><tr><th>Başlangıç</th><th>1 ay</th><th>30 gün</th></tr></thead>
<tbody>
<tr><td>15 Ocak 2026</td><td>15 Şubat 2026</td><td>14 Şubat 2026</td></tr>
<tr><td>31 Ocak 2026</td><td>28 Şubat 2026</td><td>2 Mart 2026</td></tr>
</tbody>
</table></div>
<p>Bunlar takvim karşılıklarıdır. Son gün hafta sonuna veya tatile rastlarsa ilk iş günü ayrıca değerlendirilir.</p>
<h2>E-tebligatla birlikte</h2>
<p>Ulaşma tarihi 29 Ocak 2026 ise kanuni tebliğ günü 3 Şubat’tır. Bu tarihten bir ay 3 Mart, 30 gün 5 Mart sonucunu verir.</p>
<h2>Lexote’de</h2>
<p>Belgede veya kanunda yazan birimi seçin; bir ayı 30 güne çevirmeyin. Örnekteki 15 Şubat pazara denk geldiği için ilk iş günü (16 Şubat) bilgi olarak yazılır.</p>
<p>Hesaplama değiştiğinde eski notun tarihi sessizce değişmez. Eski ve yeni tarihi görür, “Yeni tarihi uygula” ile onaylarsınız.</p>''',
            'sources': [(HMK, '6100 sayılı HMK m.92–93')],
        },
        'en': {
            'tag': 'Units', 'title': 'Why is one month different from 30 days?',
            'lead': 'A period in months follows the calendar; a period in days is a day count. Lexote offers them as separate options.',
            'card': 'Calendar months and day counts give different last days from the same start.',
            'peek': {
                'fields': [('Service date', 'January 15, 2026')],
                'chips': ['1 month', '30 days', '60 days'], 'on': '1 month',
                'label': 'Date to save (1 month):', 'date': 'Sunday, February 15, 2026',
                'notes': [('For reference: Sunday, February 15 is not a working day. Applying the working-day rule gives an alternative date of Monday, February 16.', '')],
                'caption': '“1 month” and “30 days” are separate options.',
            },
            'body': '''<p>For periods in days, the day of service is not counted. Periods in weeks, months or years end on the corresponding day of the last week, month or year; if that day does not exist, the last day of the month is used (Code of Civil Procedure, HMK Article 92).</p>
<h2>Same start, different last day</h2>
<div class="table-wrap"><table>
<thead><tr><th>Start</th><th>1 month</th><th>30 days</th></tr></thead>
<tbody>
<tr><td>15 January 2026</td><td>15 February 2026</td><td>14 February 2026</td></tr>
<tr><td>31 January 2026</td><td>28 February 2026</td><td>2 March 2026</td></tr>
</tbody>
</table></div>
<p>These are calendar results. If the last day falls on a weekend or holiday, the next working day is assessed separately.</p>
<h2>Combined with electronic service</h2>
<p>If the document reached UETS on 29 January 2026, service is deemed made on 3 February. One month from that date gives 3 March; 30 days gives 5 March.</p>
<h2>In Lexote</h2>
<p>Choose the unit stated in the document or the law; do not replace one month with 30 days. In the example, 15 February is a Sunday, so the next working day (16 February) is shown for reference.</p>
<p>A changed calculation never silently changes an existing note. You see the old and new dates and confirm with “Apply the new date”.</p>''',
            'sources': [(HMK, 'Law No. 6100 (HMK), Articles 92–93')],
        },
    },
    {
        'tr_slug': 'e-tebligat.html', 'en_slug': 'electronic-service.html',
        'tr': {
            'tag': 'E-tebligat', 'title': 'E-tebligatta beş gün hangi aşamada hesaplanır?',
            'lead': 'UETS’ye ulaşma tarihi, kanuni tebliğ günü ve hukuki süre ayrı aşamalardır. Lexote üçünü ayrı gösterir.',
            'card': 'Önce beş gün, sonra süre: UETS’ye ulaşma tarihinden son güne.',
            'peek': {
                'fields': [('UETS’ye ulaşma tarihi', '29 Ocak 2026')],
                'chips': ['2 Hafta', '1 Ay', '30 Gün'], 'on': '1 Ay', 'switch': 'E-tebligat ile geldi',
                'label': 'Kaydedilecek tarih (1 Ay):', 'date': '3 Mart 2026, Salı',
                'notes': [('UETS’ye ulaşma tarihinden 5 takvim günü sonra tebliğ: 3 Şubat Salı. Seçilen süre bunun üzerine eklenir; son tarih 3 Mart Salı.', '')],
                'caption': '“E-tebligat ile geldi” açık.',
            },
            'body': '''<p>Elektronik tebligat, muhatabın elektronik adresine ulaştığı tarihi izleyen beşinci günün sonunda yapılmış sayılır (7201 sayılı Kanun m.7/a). Ulaşma günü bu beş güne dâhil edilmez. Hukuki süre bu tarihten itibaren kendi kurallarıyla hesaplanır.</p>
<h2>İki ayrı aşama</h2>
<ol>
<li><strong>UETS’ye ulaşma:</strong> 29 Ocak 2026.</li>
<li><strong>Kanuni tebliğ:</strong> beş takvim günü sonra, 3 Şubat 2026 gününün sonunda.</li>
<li><strong>Bir aylık sürenin son günü:</strong> 3 Şubat üzerinden 3 Mart 2026.</li>
</ol>
<p>29 Ocak’a önce bir ay, sonra beş gün eklemek aynı sonucu vermez.</p>
<h2>Lexote’de</h2>
<p>Süre Ekle’de “E-tebligat ile geldi” anahtarını açın ve UETS’ye ulaşma tarihini girin. Lexote kanuni tebliğ tarihini ayrıca yazar ve seçilen süreyi bu tarihe ekler. Kanuni tebliğ tarihini zaten girdiyseniz anahtarı açmayın; aksi hâlde beş gün iki kez eklenir.</p>
<p>Lexote UETS’ye bağlanmaz ve tebligat belgesini okumaz. Seçtiğiniz saat kişisel hatırlatma saatidir; hukuki son işlem saati değildir.</p>''',
            'sources': [(TEBLIGAT, '7201 sayılı Kanun m.7/a'), (E_YON, 'Elektronik Tebligat Yönetmeliği m.9/6 (Adalet Bakanlığı)')],
        },
        'en': {
            'tag': 'E-service', 'title': 'When are the five days for electronic service added?',
            'lead': 'UETS receipt, deemed service and the time limit are separate stages. Lexote shows all three.',
            'card': 'Five days first, then the period: from UETS receipt to the last day.',
            'peek': {
                'fields': [('Date received in UETS', 'January 29, 2026')],
                'chips': ['2 weeks', '1 month', '30 days'], 'on': '1 month', 'switch': 'Received by e-notification',
                'label': 'Date to save (1 month):', 'date': 'Tuesday, March 3, 2026',
                'notes': [('Service is deemed made 5 calendar days after receipt: Tuesday, February 3. The selected time limit is added to this date; the deadline is Tuesday, March 3.', '')],
                'caption': '“Received by e-notification” turned on.',
            },
            'body': '''<p>Electronic service is deemed made at the end of the fifth day after the document reaches the recipient’s electronic address (Law No. 7201, Article 7/a). The day of receipt is not counted. The time limit then runs from that date under its own rules.</p>
<h2>Separate stages</h2>
<ol>
<li><strong>Received in UETS:</strong> 29 January 2026.</li>
<li><strong>Deemed service:</strong> five calendar days later, at the end of 3 February 2026.</li>
<li><strong>Last day of a one-month period:</strong> 3 March 2026, counted from 3 February.</li>
</ol>
<p>Adding one month to 29 January and then five days does not give the same result.</p>
<h2>In Lexote</h2>
<p>In Add Duration, turn on “Received by e-notification” and enter the date the document reached UETS. Lexote shows the deemed service date separately and adds the selected period to it. If you already entered the deemed service date, leave the switch off; otherwise the five days are added twice.</p>
<p>Lexote does not connect to UETS or read service documents. The time you choose is a personal reminder time, not the legal filing cut-off.</p>''',
            'sources': [(TEBLIGAT, 'Law No. 7201, Article 7/a'), (E_YON, 'Electronic Service Regulation, Article 9(6), Ministry of Justice')],
        },
    },
    {
        'tr_slug': 'adli-tatil.html', 'en_slug': 'judicial-recess.html',
        'tr': {
            'tag': 'Adli tatil', 'title': 'Adli tatil süreyi ne zaman uzatır?',
            'lead': 'HMK, İYUK ve CMK’da kural farklıdır. Lexote seçtiğiniz usule göre uyarır; kaydedilen tarihi kendiliğinden değiştirmez.',
            'card': 'HMK, İYUK ve CMK’da süre adli tatilde biterse ne olur?',
            'peek': {
                'fields': [('Tebliğ tarihi', '10 Ağustos 2026'), ('Usul', 'HMK')],
                'chips': ['1 Hafta', '2 Hafta', '10 Gün'], 'on': '2 Hafta', 'switch': 'Adli tatile tabi',
                'label': 'Kaydedilecek tarih (2 Hafta):', 'date': '24 Ağustos 2026, Pazartesi',
                'notes': [('Bilgi: Adli tatile tabi işlerde alternatif tarih 7 Eylül Pazartesi.', ''),
                          ('Adli tatil uyarısı: Dönem adli tatille kesişiyor. Her süre otomatik uzamaz.', 'warn')],
                'caption': 'HMK seçili, “Adli tatile tabi” açık.',
            },
            'body': f'''<p>Adli tatil her yıl 20 Temmuz’da başlar ve 31 Ağustos’ta biter (HMK m.102; İYUK m.61 ve CMK m.331 aynı dönemi öngörür). Süre bu dönemde biterse ne olacağı usul kanununa göre değişir.</p>
<h2>Üç usul, üç kural</h2>
<div class="table-wrap"><table>
<thead><tr><th>Usul</th><th>Süre adli tatilde biterse</th><th>Lexote’de</th></tr></thead>
<tbody>
<tr><td>HMK m.104</td><td>Adli tatile tabi işlerde, tatilin bittiği günden itibaren bir hafta uzamış sayılır.</td><td>Alternatif tarihi bilgi olarak yazar.</td></tr>
<tr><td>İYUK m.8/3</td><td>Ara vermenin sona erdiği günü izleyen tarihten itibaren yedi gün uzamış sayılır.</td><td>Alternatif tarihi bilgi olarak yazar.</td></tr>
<tr><td>CMK m.331/4</td><td>Adli tatile rastlayan süreler işlemez; tatilin bittiği günden itibaren üç gün uzamış sayılır.</td><td>Tarih üretmez, uyarı gösterir.</td></tr>
</tbody>
</table></div>
<h2>Lexote’de</h2>
<ol>
<li>Süre Ekle’de usulü seçin: HMK, İYUK veya CMK.</li>
<li>Son gün adli tatile rastlarsa HMK ve İYUK’ta “Adli tatile tabi” anahtarı görünür.</li>
<li>Anahtarı açtığınızda uzamış tarih bilgi satırında yazılır. Örnekte 24 Ağustos yerine 7 Eylül.</li>
</ol>
<p>Kaydedilen tarih ve hatırlatmalar takvim karşılığında kalır. Uzamış tarihi kullanmak isterseniz son günü takvimden seçin.</p>
<p>CMK seçiliyken süre adli tatille kesişirse “Adli tatil uyarısı” görünür. Tutuklu ve ivedi işler gibi istisnalar bulunduğu için tarih otomatik hesaplanmaz.</p>
<h2>Dikkat</h2>
<ul>
<li>HMK m.103’te sayılan ve adli tatilde de görülen işler (ör. nafaka, ihtiyati tedbir) adli tatile tabi değildir; bu uzama onlara uygulanmaz.</li>
<li>HMK’daki uzama, bu Kanunun belirlediği süreler içindir. Maddi hukuk süreleri ayrıca değerlendirilir.</li>
<li>Uzamış son gün hafta sonuna veya tatile rastlarsa Lexote ilk iş gününü gösterir.</li>
</ul>''',
            'sources': [(HMK, '6100 sayılı HMK m.102–104'), (IYUK, '2577 sayılı İYUK m.8 ve 61'), (CMK, '5271 sayılı CMK m.331')],
        },
        'en': {
            'tag': 'Judicial recess', 'title': 'When does the judicial recess extend a deadline?',
            'lead': 'Civil, administrative and criminal procedure apply different rules. Lexote warns according to the procedure you choose and never changes the saved date on its own.',
            'card': 'What happens when a period ends during the recess under HMK, İYUK and CMK.',
            'peek': {
                'fields': [('Service date', 'August 10, 2026'), ('Procedure', 'HMK')],
                'chips': ['1 week', '2 weeks', '10 days'], 'on': '2 weeks', 'switch': 'Subject to judicial recess',
                'label': 'Date to save (2 weeks):', 'date': 'Monday, August 24, 2026',
                'notes': [('For reference: For matters subject to the judicial recess, the alternative date is Monday, September 7.', ''),
                          ('Judicial recess warning: This period overlaps the judicial recess. Extensions are conditional.', 'warn')],
                'caption': 'HMK selected, “Subject to judicial recess” turned on.',
            },
            'body': f'''<p>The judicial recess runs every year from 20 July to 31 August (Code of Civil Procedure, HMK Article 102; Administrative Procedure Law, İYUK Article 61 and Code of Criminal Procedure, CMK Article 331 set the same period). What happens when a period ends within it depends on the procedural law.</p>
<h2>Three procedures, three rules</h2>
<div class="table-wrap"><table>
<thead><tr><th>Law</th><th>If the period ends in the recess</th><th>In Lexote</th></tr></thead>
<tbody>
<tr><td>HMK Art. 104</td><td>For matters subject to the recess, the period is deemed extended by one week from the day the recess ends.</td><td>Shows the alternative date for reference.</td></tr>
<tr><td>İYUK Art. 8(3)</td><td>The period is deemed extended by seven days from the date following the end of the recess.</td><td>Shows the alternative date for reference.</td></tr>
<tr><td>CMK Art. 331(4)</td><td>Periods falling within the recess do not run; they are deemed extended by three days from the day it ends.</td><td>No date; shows a warning.</td></tr>
</tbody>
</table></div>
<h2>In Lexote</h2>
<ol>
<li>In Add Duration, choose the procedure: HMK, İYUK or CMK.</li>
<li>If the last day falls in the recess, the “Subject to judicial recess” switch appears for HMK and İYUK.</li>
<li>Turn it on to see the extended date in a reference note: 7 September instead of 24 August in the example.</li>
</ol>
<p>The saved date and reminders stay on the calendar result. To use the extended date, pick the last day from the calendar.</p>
<p>With CMK selected, a “Judicial recess warning” appears when the period overlaps the recess. Because of exceptions such as detention and urgent matters, no date is calculated automatically.</p>
<h2>Keep in mind</h2>
<ul>
<li>Matters listed in HMK Article 103 and heard during the recess (such as maintenance and interim measures) are not subject to it; the extension does not apply to them.</li>
<li>The HMK extension covers periods set by that Code. Substantive-law periods are assessed separately.</li>
<li>If the extended last day falls on a weekend or holiday, Lexote shows the next working day.</li>
</ul>''',
            'sources': [(HMK, 'Law No. 6100 (HMK), Articles 102–104'), (IYUK, 'Law No. 2577 (İYUK), Articles 8 and 61'), (CMK, 'Law No. 5271 (CMK), Article 331')],
        },
    },
    {
        'tr_slug': 'is-gunu.html', 'en_slug': 'working-days.html',
        'tr': {
            'tag': 'İş günü', 'title': 'İş günüyle verilen süreler nasıl sayılır?',
            'lead': 'Bazı süreler kanunda iş günü olarak belirlenir. Lexote bu hesabı ayrıca gösterir; genel kuralda tatiller süreye dâhildir.',
            'card': 'Aynı on gün, takvim ve iş günü hesabında iki farklı son gün.',
            'peek': {
                'fields': [('Tebliğ tarihi', '5 Ocak 2026')],
                'chips': ['10 Gün', '15 Gün', '30 Gün'], 'on': '10 Gün', 'switch': 'İş günü olarak say',
                'label': 'Kaydedilecek tarih (10 Gün):', 'date': '15 Ocak 2026, Perşembe',
                'notes': [('Bilgi: İş günü hesabıyla alternatif tarih 19 Ocak Pazartesi.', '')],
                'caption': '“İş günü olarak say” açık.',
            },
            'body': '''<p>Genel kuralda tatiller süreye dâhildir. Bazı hükümler ise süreyi iş günü olarak belirler. Örneğin işçi, kesinleşen mahkeme kararının tebliğinden itibaren on iş günü içinde işe başlamak için işverene başvurmalıdır (İş Kanunu m.21).</p>
<h2>Aynı on gün, iki sonuç</h2>
<div class="table-wrap"><table>
<thead><tr><th>Hesap</th><th>Son gün</th></tr></thead>
<tbody>
<tr><td>Takvim günü</td><td>15 Ocak 2026, Perşembe</td></tr>
<tr><td>İş günü</td><td>19 Ocak 2026, Pazartesi</td></tr>
</tbody>
</table></div>
<p>Tebliğ 5 Ocak 2026 Pazartesi. İş günü hesabında iki hafta sonu atlanır.</p>
<h2>Lexote’de</h2>
<p>“İş günü olarak say” anahtarı yalnızca gün olarak verilen sürelerde görünür. Açıkken cumartesi, pazar ve resmî tatiller sayılmaz; sonuç bilgi satırında yazılır. Kaydedilen tarih takvim karşılığında kalır.</p>
<h2>Dikkat</h2>
<ul>
<li>Anahtarı yalnızca kanunda iş günü olarak belirlenen süreler için açın.</li>
<li>Lexote cumartesiyi iş günü saymaz. Uyguladığınız hükmün iş gününü nasıl tanımladığını kontrol edin.</li>
</ul>''',
            'sources': [(IS_K, '4857 sayılı İş Kanunu m.21'), (HMK, '6100 sayılı HMK m.93')],
        },
        'en': {
            'tag': 'Working days', 'title': 'How are periods in working days counted?',
            'lead': 'Some periods are set in working days by law. Lexote shows that calculation separately; under the general rule, holidays count.',
            'card': 'The same ten days give two different last days.',
            'peek': {
                'fields': [('Service date', 'January 5, 2026')],
                'chips': ['10 days', '15 days', '30 days'], 'on': '10 days', 'switch': 'Count working days',
                'label': 'Date to save (10 days):', 'date': 'Thursday, January 15, 2026',
                'notes': [('For reference: Counting working days gives an alternative date of Monday, January 19.', '')],
                'caption': '“Count working days” turned on.',
            },
            'body': '''<p>Under the general rule, holidays count towards a period. Some provisions, however, set the period in working days. For example, an employee must apply to the employer within ten working days of service of the final court decision to return to work (Labour Law, Article 21).</p>
<h2>The same ten days, two results</h2>
<div class="table-wrap"><table>
<thead><tr><th>Count</th><th>Last day</th></tr></thead>
<tbody>
<tr><td>Calendar days</td><td>Thursday, 15 January 2026</td></tr>
<tr><td>Working days</td><td>Monday, 19 January 2026</td></tr>
</tbody>
</table></div>
<p>Service on Monday, 5 January 2026. The working-day count skips two weekends.</p>
<h2>In Lexote</h2>
<p>The “Count working days” switch appears only for periods in days. When on, Saturdays, Sundays and public holidays are skipped and the result is shown in a reference note. The saved date stays on the calendar result.</p>
<h2>Keep in mind</h2>
<ul>
<li>Turn the switch on only for periods the law sets in working days.</li>
<li>Lexote does not count Saturday as a working day. Check how the provision you apply defines working days.</li>
</ul>''',
            'sources': [(IS_K, 'Law No. 4857 (Labour Law), Article 21'), (HMK, 'Law No. 6100 (HMK), Article 93')],
        },
    },
]


def esc(text):
    return html.escape(text, quote=True)


def url(lang, slug=''):
    return f"{BASE}/{UI[lang]['dir']}/{slug}"


def path(lang, slug=''):
    return f"/{UI[lang]['dir']}/{slug}"


def shared_parts(lang):
    """Ana sayfanın indirme bölümü ve altbilgisi; bağlantılar köke göre."""
    page = (ROOT / ('index.html' if lang == 'tr' else 'en/index.html')).read_text()
    download = re.search(r'<section class="download" id="indir">.*?</section>', page, re.S).group(0)
    download = download.replace(' reveal"', '"').replace('class="container reveal"', 'class="container"')
    footer = re.search(r'<footer class="footer">.*?</footer>', page, re.S).group(0)
    home = UI[lang]['home']
    footer = footer.replace('href="./"', f'href="{home}"')
    for name in ('privacy.html', 'terms.html'):
        footer = footer.replace(f'href="{name}"', f'href="{home}{name}"')
    return download, footer


def head(lang, title, desc, canonical, alternates, schema, og_type='article'):
    other = 'en' if lang == 'tr' else 'tr'
    image = '/og-image.jpg' if lang == 'tr' else '/og-image-en.jpg'
    links = ''.join(
        f'\n  <link rel="alternate" hreflang="{code}" href="{href}">' for code, href in alternates
    )
    return f'''<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} — Lexote</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{canonical}">{links}
  <meta name="theme-color" content="#0c110f">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{BASE}{image}?v=r09">
  <meta property="og:locale" content="{'tr_TR' if lang == 'tr' else 'en_GB'}">
  <link rel="icon" type="image/png" sizes="96x96" href="/favicon-96.png?v=r09">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v=r09">
  <link rel="preload" href="/fonts/newsreader-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{CSS}">
  <link rel="stylesheet" href="{GUIDE_CSS}">
  <script src="/language.js?v=20261027-language" defer></script>
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>'''


def navbar(lang, tr_href, en_href):
    ui = UI[lang]
    tr_cur = ' aria-current="page"' if lang == 'tr' else ''
    en_cur = ' aria-current="page"' if lang == 'en' else ''
    return f'''<body>
  <header class="navbar scrolled">
    <div class="container nav-inner">
      <a class="brand" href="{ui['home']}" aria-label="{ui['home_label']}">
        <img class="mark" src="/brand/icon.png?v=r09" width="36" height="36" alt="">
        <img class="brand-wordmark" src="/brand/wordmark-white.png?v=r09" width="112" height="44" alt="Lexote">
      </a>
      <div class="nav-actions">
        <nav class="language-switch" aria-label="Language / Dil">
          <a data-language-link href="{tr_href}" hreflang="tr" lang="tr"{tr_cur} title="Türkçe">TR</a>
          <a data-language-link href="{en_href}" hreflang="en" lang="en"{en_cur} title="English">EN</a>
        </nav>
        <a class="btn btn-ghost" href="{ui['home']}#indir">{ui['download']}</a>
      </div>
    </div>
  </header>'''


def peek(lang, p):
    ui = UI[lang]
    fields = ''.join(
        f'\n        <div class="peek-field"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in p['fields']
    )
    chips = ''.join(
        f'<span class="on">{esc(c)}</span>' if c == p['on'] else f'<span>{esc(c)}</span>' for c in p['chips']
    )
    switch = f'\n      <p class="peek-switch">{esc(p["switch"])}</p>' if p.get('switch') else ''
    notes = ''.join(
        f'\n        <p class="peek-note{" warn" if kind else ""}">{esc(text)}</p>' for text, kind in p['notes']
    )
    return f'''
    <figure class="peek">
      <div class="peek-card">
      <p class="peek-title">{ui['peek']}<span>Lexote</span></p>
      <dl>{fields}
      </dl>
      <div class="peek-chips">{chips}</div>{switch}
      <div class="peek-result">
        <p class="peek-label">{esc(p['label'])}</p>
        <p class="peek-date">{esc(p['date'])}</p>{notes}
      </div>
      </div>
      <figcaption>{esc(p['caption'])}</figcaption>
    </figure>'''


def guide_list(lang, current=None):
    items = []
    for g in GUIDES:
        slug = g[f'{lang}_slug']
        c = g[lang]
        cur = ' aria-current="page"' if slug == current else ''
        items.append(
            f'\n        <a href="{path(lang, slug)}"{cur}><small>{esc(c["tag"])}</small>'
            f'<strong>{esc(c["title"])}</strong><span>{esc(c["card"])}</span></a>'
        )
    return '<div class="guide-list">' + ''.join(items) + '\n      </div>'


def publisher():
    return {'@type': 'Organization', 'name': 'Lexote', 'url': BASE + '/'}


def label_cells(body):
    """Dar ekranda tablo satırları alt alta dizilir; her hücre başlığını taşır."""
    def table(match):
        block = match.group(0)
        heads = re.findall(r'<th>(.*?)</th>', block)
        def row(m):
            cells = iter(heads)
            return re.sub(r'<td>', lambda _: f'<td data-label="{esc(next(cells))}">', m.group(0))
        return re.sub(r'<tr>(?:(?!</tr>).)*?<td>.*?</tr>', row, block, flags=re.S)
    return re.sub(r'<table>.*?</table>', table, body, flags=re.S)


def guide_page(lang, g, download, footer):
    ui = UI[lang]
    c = g[lang]
    slug = g[f'{lang}_slug']
    tr_url, en_url = url('tr', g['tr_slug']), url('en', g['en_slug'])
    canonical = url(lang, slug)
    schema = {
        '@context': 'https://schema.org', '@type': 'TechArticle', 'headline': c['title'],
        'description': c['lead'], 'inLanguage': lang, 'dateModified': CHECKED,
        'mainEntityOfPage': canonical, 'isPartOf': {'@type': 'CollectionPage', 'url': url(lang)},
        'about': {'@type': 'MobileApplication', 'name': 'Lexote', 'url': BASE + ui['home']},
        'publisher': publisher(),
    }
    sources = '; '.join(f'<a href="{href}">{esc(label)}</a>' for href, label in c['sources'])
    return '\n'.join([
        head(lang, c['title'], c['lead'], canonical,
             [('tr', tr_url), ('en', en_url), ('x-default', tr_url)], schema),
        navbar(lang, path('tr', g['tr_slug']), path('en', g['en_slug'])),
        f'''
  <section class="doc-hero guide-hero">
    <div class="container">
      <p class="eyebrow"><a href="{path(lang)}">{ui['eyebrow']}</a></p>
      <h1>{esc(c['title'])}</h1>
      <p class="lead">{esc(c['lead'])}</p>
    </div>
  </section>
  <main>
  <div class="doc">
  <div class="container guide-grid">
    <div class="doc-body">
{label_cells(c['body'])}
      <div class="guide-scope">
        <p><strong>{ui['sources']}:</strong> {sources}. {ui['checked']}</p>
        <p>{ui['scope']}</p>
      </div>
    </div>{peek(lang, c['peek'])}
  </div>
  </div>
  <section class="guide-more" aria-label="{ui['more']}">
    <div class="container">
      <h2><a href="{path(lang)}">{ui['more']}</a></h2>
      {guide_list(lang, slug)}
    </div>
  </section>
  {download}
  </main>

  {footer}
</body>
</html>
'''])


def index_page(lang, download, footer):
    ui = UI[lang]
    tr_url, en_url = url('tr'), url('en')
    canonical = url(lang)
    schema = {
        '@context': 'https://schema.org', '@type': 'CollectionPage', 'name': ui['index_title'],
        'description': ui['index_desc'], 'inLanguage': lang, 'dateModified': CHECKED,
        'url': canonical, 'publisher': publisher(),
        'hasPart': [{'@type': 'TechArticle', 'headline': g[lang]['title'], 'url': url(lang, g[f'{lang}_slug'])} for g in GUIDES],
    }
    return '\n'.join([
        head(lang, ui['index_title'], ui['index_desc'], canonical,
             [('tr', tr_url), ('en', en_url), ('x-default', tr_url)], schema, og_type='website'),
        navbar(lang, path('tr'), path('en')),
        f'''
  <section class="doc-hero guide-hero">
    <div class="container">
      <p class="eyebrow">{ui['eyebrow']}</p>
      <h1>{ui['index_h1']}</h1>
      <p class="lead">{esc(ui['index_lead'])}</p>
    </div>
  </section>
  <main>
  <div class="doc guide-index">
    <div class="container">
      {guide_list(lang)}
      <div class="guide-scope">
        <p>{ui['scope']}</p>
      </div>
    </div>
  </div>
  {download}
  </main>

  {footer}
</body>
</html>
'''])


def main():
    for lang in ('tr', 'en'):
        download, footer = shared_parts(lang)
        folder = ROOT / UI[lang]['dir']
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'index.html').write_text(index_page(lang, download, footer))
        for g in GUIDES:
            (folder / g[f'{lang}_slug']).write_text(guide_page(lang, g, download, footer))
        print(f"{UI[lang]['dir']}/: {len(GUIDES)} rehber + dizin")


if __name__ == '__main__':
    main()
