<p align="center"><a href="README.md">English</a> · <a href="README.ar.md">العربية</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.zh-CN.md">简体中文</a></p>

# Python masaüstü uygulamaları için PWF Auth

Bu Tkinter örneğinde lisans anahtarıyla veya müşteri hesabıyla oturum açabilirsiniz. Bir deneme anahtarıyla giriş yapın ve geliştirici panelinde lisansı duraklatın. Uygulama bir sonraki oturum kontrolünde giriş ekranına döner ve nedenini gösterir.

**Örnek 1.2.0** · [Python SDK 1.9.1](https://pypi.org/project/pwfauth/1.9.1/) · [SDK kılavuzu](https://pwfauth.com/docs/sdk-python) · [Yükseltme](MIGRATION.md)

![Lisansın kalan süresi ve destek numarası](docs/dashboard.png)

Arayüz İngilizcedir. Ekran görüntüleri çalışan uygulamadan deneme verileriyle alınmıştır.

## Çalıştırma

Tkinter ile Python 3.9 veya üzeri gerekir. Kurulumu `python -m tkinter` ile kontrol edin. Debian ve Ubuntu’da `python3-tk` ve `python3-venv` gerekebilir.

**Windows** — Arşivi çıkarıp `run.bat` dosyasına çift tıklayın. Betik sanal ortamı oluşturur veya günceller. PowerShell kullanıyorsanız proje klasöründe şu komutları çalıştırın.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS ve Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

1. [Applications](https://pwfauth.com/applications) sayfasında bir deneme uygulaması oluşturun. **App settings** bölümünden uygulamanın gizli anahtarını kopyalayın.
2. **Set app secret for this run** düğmesine basıp 64 onaltılık karakteri girin. Geliştirme sırasında uygulamayı başlatmadan önce `PWFAUTH_SECRET` ortam değişkenini de ayarlayabilirsiniz. Örnek, giriş bilgilerini ayar dosyasına yazmaz.
3. **License key** ile bir deneme lisansı, **Account** ile mevcut bir müşteri hesabı kullanın. Giriş yapınca bilgisayar lisansa veya hesaba bağlanabilir. Geliştirici paneli parolanızı girmeyin.

![Lisansla giriş](docs/login.png)

<details>
<summary>Müşteri hesabıyla giriş</summary>

![Hesapla giriş](docs/account.png)

</details>

## Deneyebileceğiniz işlemler

| Bölüm | İşlem |
| --- | --- |
| Overview | Yerel bitiş saatini ve kalan süreyi inceleyin. **Copy ID** ile sekiz haneli destek numarasını kopyalayın. Lisans anahtarınızı paylaşmayın. |
| Customer portal | Cihazlar ve indirmeler için [müşteri portalını](https://pwfauth.com/customer) açın. Bağlantı giriş bilgisi içermez. |
| Add-ons | Bir eklenti anahtarı kullanın. Paneldeki değişiklikler bir sonraki oturum kontrolünde veya **Refresh** ile görünür. |
| Protected files | Dosyanın **App settings → Files** altındaki tam adını girin. SDK, kaydetme penceresini açmadan önce SHA-256 değerini doğrular. Dosya çalıştırılmaz. |
| Diagnostics | Sürümleri, giriş yöntemini, kontrol aralığını, eklenti sayısını ve durumu kopyalayın. Anahtarlar, hesap bilgileri, cihaz ve oturum kimlikleri bu özette yer almaz. |

![Eklentiler](docs/addons.png)

<details>
<summary>Korumalı dosyalar, tanılama ve lisans taşıma</summary>

![Dosya indirme](docs/files.png)
![Tanılama](docs/diagnostics.png)

Anahtar başka bir cihaza bağlıysa **Move this license to this PC**, `reset_hardware_id()` çağrısından önce onay ister. Taşıma işlemi anahtara bağlı **tüm cihazların** bağlantısını kaldırır. Geliştiricinin belirlediği kurallar ve bekleme süresi geçerlidir. Onay gerekiyorsa portaldan talep gönderin.

![Lisans taşıma](docs/move-license.png)

</details>

## Kod ve testler

- [session.py](session.py) oturum açar ve düzenli kontrolleri başlatır. Anahtarla girişlerde `sample_opens` sayacı artar. Eşzamanlı işlemlerde bu sayaç bazı girişleri kaçırabilir.
- [app.py](app.py) ağ işlemlerini ayrı bir iş parçacığında yürütür. Kuyruk üzerinden gelen eski oturum sonuçları yok sayılır. Ortak Tk bileşenleri [ui.py](ui.py) içindedir.
- [requirements.txt](requirements.txt) SDK paketini SHA-256 ile sabitler. SDK V2 imzalarını ve yanıt boyutunu denetler. Art arda yanıt alınamazsa oturumu kapatır. `CLIENT_TOO_OLD` uygulamanın güncellenmesi gerektiğini belirtir.
- Gizli anahtarı Git’e veya ekran görüntülerine eklemeyin. Yerel yapılandırma incelenebilir. Ücretli özelliklere erişimi sunucuda doğrulayın.

Sanal ortamı etkinleştirip `python -m unittest discover -s tests -v` çalıştırın. Testler gerçek hesap gerektirmez, Tk ve örnek API yanıtlarını kullanır. Ekransız Linux için `xvfb-run -a python -m unittest discover -s tests -v` çalıştırın.

[Portal videosu](https://youtu.be/9el-Mx-jdGo) · [Eğitimler](https://www.youtube.com/@pwfauth) · [MIT lisansı](LICENSE)
