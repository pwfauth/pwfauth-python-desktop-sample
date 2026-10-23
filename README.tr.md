<p align="center"><a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <b>Türkçe</b> · <a href="README.ar.md">العربية</a></p>
<p align="center">Video eğitimleri: <a href="https://www.youtube.com/@pwfauth">youtube.com/@pwfauth</a></p>

# PWF Auth Python Masaüstü Örneği

Bu sürüm `pwfauth` **1.5.0** kullanır. Gereksinimler dosyası, PyPI'daki wheel paketini sürüm numarası ve SHA-256 ile sabitleyerek kurar. 1.3.0'dan eski sürümler mevcut sunucuyla iletişim kuramaz (sunucu yanıtlarını yeni bir anahtarla imzalar), bu yüzden eski kopyaları güncelleyin

Resmi [`pwfauth` Python paketi](https://pypi.org/project/pwfauth/) (sürüm 1.5.0) için İngilizce arayüzlü bir Tkinter masaüstü istemcisi. Uygulama:

- lisans anahtarıyla oturum açar;
- arka planda çalışan düzenli kontrol (heartbeat) ile oturumu canlı tutar;
- sunucu oturumu sonlandırdığında oturumu kapatır;
- giriş yanıtının tamamını panel ekranında gösterir;
- anahtar için sunucuda bir değer saklar (kullanıcı değişkeni)

![Oturum açtıktan sonra panel ekranı](docs/dashboard.png)

## Örnekte neler var

- **Lisans anahtarıyla oturum açma.** `login()`, anahtarı bu bilgisayara bağlar. Ardından panel ekranında şunlar görünür:
  - anahtarın durumu, türü, bitiş tarihi ve kalan süresi;
  - anahtarı kimin sattığı;
  - yanıtın tüm alanları
- **Uzaktan durdurma (kill switch).** `start_heartbeat()`, oturum açıldıktan sonra çalışır. Anahtarı PWF Auth panelinde yasakladığınızda, duraklattığınızda veya sıfırladığınızda ya da anahtarın süresi dolduğunda paket `on_session_ended` fonksiyonunu çağırır ve uygulama, nedenini göstererek oturum açma sayfasına döner
  - Bu geri çağırma (callback), heartbeat iş parçacığında çalışır. Tkinter yalnızca kendi iş parçacığından kullanılabildiği için uygulama onu bir kuyruk üzerinden Tkinter iş parçacığına aktarır
  - Bilgisayarın saatini değiştirmek bunu atlatmaz. Paket yanlış saati kendiliğinden düzeltir, sunucu saati reddetmeye devam ederse de oturum sona erer
- **Lisansı yeni bir bilgisayara taşıma.** Anahtar başka bir bilgisayara bağlıysa oturum açma sayfası **Move this license to this PC** seçeneğini sunar. Bu seçenek `reset_hardware_id()` çağırır, ardından yeniden oturum açar. İki taşıma arasında geliştiricinin belirlediği bekleme süresi uygulanır (varsayılan olarak 12 saat)

  ![Move this license to this PC](docs/move-license.png)

- **Kullanıcı değişkenleri.** Oturum açıldıktan sonra uygulama `sample_opens` değerini okur, bir artırır ve `get_variable()` / `set_variable()` ile kaydeder. Başlığın altında "Opened N times with this key" yazısını gösterir ve anahtarın tüm değişkenlerini (`get_variables()`) ayrıntılar tablosunda listeler. Anahtarı panelinizde açın (**Licences → anahtar → Variables**): sayaç oradadır ve orada değiştirdiğiniz değer, uygulamanın bir sonraki açılışta okuyacağı değerdir. Değişkenler anahtarla birlikte yeni bilgisayara taşınır
- **Anlaşılır hatalar.** Uygulama şu durumlarda sade bir mesaj gösterir:
  - internet bağlantısı olmadığında;
  - sunucu, uygulama gizli anahtarını (app secret) reddettiğinde (HTTP 401);
  - bir yanıt şifresiz olduğu hâlde başarılı olduğunu iddia ettiğinde, yani yanıt lisans sunucusundan değil de bir proxy'den, hosts dosyasındaki bir kayıttan veya sahte bir sunucudan geldiğinde;
  - `app.py` içindeki gizli anahtar hâlâ yer tutucu değerdeyken
- **Temiz oturum kapatma.** Hem **Sign Out** düğmesi hem de pencereyi kapatmak oturumu sunucuda hemen sonlandırır

## Gereksinimler

- Windows 10 veya üzeri
- Python 3.9 veya üzeri, Tkinter ile birlikte (python.org yükleyicisinde bulunur)

## Yapılandırma

64 karakterlik uygulama gizli anahtarınızı `app.py` dosyasının başına yakın bir yere yazın:

```python
APP_SECRET = "YOUR_64_CHARACTER_APP_SECRET"
```

Bunu dağıtımdan önce yapılandırın ve gerçek gizli anahtarı asla commit etmeyin. Uç nokta `https://pwfauth.com` olarak sabittir, ortam değişkenleriyle yapılan geçersiz kılmalar dikkate alınmaz

## Çalıştırma

`run.bat` dosyasına çift tıklayın. İlk çalıştırma `.venv` ortamını oluşturur ve paketi kurar. Ya da şunu çalıştırın:

```powershell
.\.venv\Scripts\python.exe app.py
```

Bu örneğin eski bir kopyasını mı yükseltiyorsunuz? `run.bat`, mevcut `.venv` ortamını `requirements.txt` dosyasına göre günceller, böylece `pwfauth` 1.5.0 eski sürümün yerini alır. `run.bat` olmadan:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Ağ işlemleri Tkinter iş parçacığının dışında çalışır, bu yüzden sunucu yanıt verirken pencere hiç donmaz
