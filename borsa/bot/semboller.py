"""İzlenen hisseler. BIST 100: 1 Ocak - 31 Mart 2027 dönemi. NASDAQ 100: 21 Aralık 2026 sonrası."""
BIST = {}
for s in """AEFES|Anadolu Efes
AGHOL|Anadolu Grubu Holding
AHGAZ|Ahlatcı Doğal Gaz
AKBNK|Akbank
AKFYE|Akfen Yenilenebilir
AKSA|Aksa Akrilik
AKSEN|Aksa Enerji
ALARK|Alarko Holding
ALBRK|Albaraka Türk
ALTNY|Altınay Savunma
ANHYT|Anadolu Hayat
ANSGR|Anadolu Sigorta
ARCLK|Arçelik
ARDYZ|ARD Bilişim
ASELS|Aselsan
ATATP|ATP Yazılım
AYGAZ|Aygaz
BERA|Bera Holding
BIMAS|BİM
BINHO|1000 Yatırımlar
BRSAN|Borusan Boru
BRYAT|Borusan Yatırım
CANTE|Çan2 Termik
CCOLA|Coca-Cola İçecek
CIMSA|Çimsa
CVKMD|CVK Maden
CWENE|CW Enerji
DOAS|Doğuş Otomotiv
DOHOL|Doğan Holding
ECILC|Eczacıbaşı İlaç
EGGUB|Ege Gübre
EKGYO|Emlak Konut
ENERY|Enerya Enerji
ENJSA|Enerjisa
ENKAI|Enka İnşaat
ENTRA|IC Enterra
EREGL|Ereğli Demir Çelik
EUREN|Europen Endüstri
FENER|Fenerbahçe
FROTO|Ford Otosan
GARAN|Garanti BBVA
GLRMK|Gülermak
GLYHO|Global Yatırım
GRSEL|Gür-Sel Turizm
GSRAY|Galatasaray
GUBRF|Gübre Fabrikaları
GWIND|Galata Wind
HALKB|Halkbank
HEKTS|Hektaş
ISCTR|İş Bankası
ISMEN|İş Yatırım
KARSN|Karsan
KCAER|Kocaer Çelik
KCHOL|Koç Holding
KORDS|Kordsa
KRDMD|Kardemir
LMKDC|Limak Çimento
MAVI|Mavi Giyim
MGROS|Migros
MPARK|MLP Sağlık
OBAMS|Oba Makarnacılık
ODAS|Odaş Elektrik
ORZAX|Orzaks
OYAKC|Oyak Çimento
PAHOL|Pasifik Holding
PETKM|Petkim
PGSUS|Pegasus
RGYAS|Rönesans GYO
RYGYO|Reysaş GYO
RYSAS|Reysaş Lojistik
SAHOL|Sabancı Holding
SARKY|Sarkuysan
SASA|Sasa Polyester
SISE|Şişecam
SKBNK|Şekerbank
SMRTG|Smart Güneş
SNGYO|Sinpaş GYO
SOKM|Şok Marketler
TABGD|TAB Gıda
TAVHL|TAV Havalimanları
TCELL|Turkcell
TCKRC|Kıraç Galvaniz
THYAO|Türk Hava Yolları
TKFEN|Tekfen Holding
TOASO|Tofaş
TRALT|Türk Altın (Koza Altın)
TRENJ|TR Doğal Enerji (İpek Enerji)
TRGYO|Torunlar GYO
TRMET|TR Anadolu Metal (Koza Metal)
TSKB|TSKB
TTKOM|Türk Telekom
TTRAK|Türk Traktör
TUKAS|Tukaş
TUPRS|Tüpraş
TURSG|Türkiye Sigorta
ULKER|Ülker
VAKBN|VakıfBank
YEOTK|Yeo Teknoloji
YKBNK|Yapı Kredi
ZOREN|Zorlu Enerji""".split("\n"):
    k, a = s.split("|"); BIST[k] = a
CIMENTO = ["AKCNS", "BTCIM", "CIMSA", "OYAKC", "LMKDC", "AFYON", "KONYA", "NUHCM", "GOLTS", "BUCIM", "BSOKE"]
NDX = """ADBE AMD ABNB GOOGL GOOG AMZN AEP AMGN ADI ANT AAPL AMAT APP ARM ASML ALAB ADSK ADP AXON BKR BKNG AVGO CDNS CTAS
CSCO CCEP CMCSA CEG CPRT COST CRWD CSX DDOG FANG DASH EXC FAST FER FTNT GEHC GM GILD HLT HONA HON IDXX INTC INTU ISRG KDP
KMB KLAC LRCX LIN LITE MAR MRVL MDLN MELI META MU MSFT MRNA MDLZ MPWR MNST NBIS NFLX NVDA NXPI ORLY PCAR PLTR PANW PAYX
PYPL PDD PEP QCOM REGN RKLB ROP ROST SNDK STX SHOP SPCX SBUX MSTR SNPS TMUS TTWO TER TSLA TXN TRI VRTX WMT WDC WDAY XEL""".split()
