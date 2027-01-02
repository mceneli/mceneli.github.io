"""İzlenen hisselerin başlangıç listeleri (1 Ocak 2027). Günlük çalışmada kaynak.py bunları KAP, Vikipedi ve Yahoo'dan yeniler."""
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
NDX_TEMEL = tuple(NDX)  # kaynak.py sonraki değişiklikleri bunun üstüne işler
# NASDAQ 100 içindeki teknoloji ve çip ağırlıklı şirketler
TEKNO = set("""ADBE AMD GOOGL AMZN ADI AAPL AMAT APP ARM ASML ALAB ADSK AVGO CDNS CSCO CRWD DDOG FTNT INTC INTU KLAC LRCX LITE
MRVL META MU MSFT MPWR NVDA NXPI PLTR PANW QCOM SNDK STX SHOP SNPS TER TXN WDC WDAY NBIS RKLB TSLA NFLX""".split())
CIP = set("AMD ADI AMAT ARM ASML ALAB AVGO INTC KLAC LRCX LITE MRVL MU MPWR NVDA NXPI QCOM SNDK STX TER TXN WDC".split())
# NASDAQ 100'de olmayan büyük teknoloji şirketleri (çoğu New York borsasında)
BUYUK = set("IBM ORCL CRM TSM NOW DELL HPE SNOW GLW APH VRT CIEN COHR SAP UBER SPOT ACN HON".split()) - set(NDX)
KUANTUM_BUYUK = "GOOGL IBM MSFT HON".split(); KUANTUM = KUANTUM_BUYUK + "RGTI IONQ QBTS QUBT INFQ ARQQ".split()  # büyükler kuantumdan az, küçükler yalnız ondan kazanır
# NASDAQ 100 dışındaki küçük yenilikçiler (Rigetti gibi). Bu yalnız başlangıç listesidir: kaynak.yenilik() her hafta yenisini bulur.
YENILIK = {}
for alan, kodlar in {"Kuantum": "RGTI IONQ QBTS QUBT INFQ ARQQ", "Çip": "CRDO NVTS AEHR ACLS SITM AMBA MXL POET AAOI LSCC RMBS ONTO CAMT COHR WOLF INDI ALGM",
                     "Yapay zekâ altyapısı": "IREN APLD CIFR CRWV", "Uzay": "ASTS LUNR RDW PL", "Nükleer": "OKLO SMR NNE",
                     "Robot": "SERV SYM", "Yapay zekâ": "TEM RXRX SOUN BBAI PATH", "Uçan araç ve sürücüsüz": "JOBY ACHR AUR"}.items():
    for k in kodlar.split(): YENILIK[k] = alan
YENILIK_ILK = dict(YENILIK)
# ABD borsalarında günlük hareketin 2 katını hedefleyen fonlar: {asıl hisse: 2x fon}. Adları Yahoo'dan doğrulandı (1 Ocak 2027).
KAT2 = dict(x.split(":") for x in """NDX:QLD NVDA:NVDL TSLA:TSLL PLTR:PLTU AMD:AMDL AVGO:AVL MU:MUU APP:APPX WDC:WDCX STX:STXX ANET:ANEL NET:NETG
LITE:LITX SPCX:SPCU ARM:ARMG META:METU MSFT:MSFU AMZN:AMZU GOOGL:GGLL AAPL:AAPU NFLX:NFXL MSTR:MSTU TSM:TSMX ASML:ASMG QCOM:QCMU INTC:LINT
MRVL:MRVU CRWD:CRWL PANW:PALU ADBE:ADBG CSCO:CSCL LRCX:LRCU AMAT:AMAU KLAC:KLAG ALAB:LABX SNDK:SNXX SHOP:SHPU IONQ:IONX RGTI:RGTX QBTS:QBTX
QUBT:QUBX CRWV:CRWG CRDO:CRDU RKLB:RKLX OKLO:OKLL SMR:SMU IREN:IREX ASTS:ASTX TEM:TEMT SOUN:SOUX NBIS:NEBX RMBS:RMBX COHR:COHX DELL:DLLL SMCI:SMCX""".split())

# ABD borsalarındaki bütün büyük hisseler {kod: [sektör, piyasa değeri milyar $]}; kaynak.abd() her gün doldurur.
ABD = {}
