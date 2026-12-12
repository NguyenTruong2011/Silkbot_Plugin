# Plugin cho Silkbot

Các plugin mở rộng cho Silkbot. Bạn chỉ cần tải plugin mình dùng, mỗi plugin là **một file `.py`**.

## Cài đặt

1. Tải file plugin cần dùng: mở file trên GitHub, bấm nút **Download raw file** (biểu tượng mũi tên tải xuống).
2. Chép file vào thư mục `Data\Python\Plugins` trong thư mục cài Silkbot.
3. Mở Silkbot (hoặc vào tab **PyPlugins** và bấm **Reload**), rồi **tích vào tên plugin** để bật. Silkbot nhớ
   các plugin đã tích cho lần mở sau.
4. Mỗi plugin có cửa sổ cài đặt riêng trong tab PyPlugins.

Không thấy tab PyPlugins: bấm biểu tượng bánh răng ở góc trên, chọn **PyPlugins**.

## Lưu ý quan trọng

- **Không đổi tên file và không sửa nội dung file**, kể cả một dấu cách. Mỗi file có chữ ký của Silkbot ở dòng
  cuối; file bị sửa hoặc đổi tên sẽ bị Silkbot bỏ qua và không hiện trong danh sách.
- Không tải bằng cách chép chữ trên trang web rồi dán vào file: hãy dùng nút **Download raw file** hoặc tải cả
  kho (**Code > Download ZIP**).
- Cài đặt của plugin được lưu trong `User\PyPlugins`.
- Nhiều plugin được viết lại từ plugin phBot. Plugin chưa ghi "đã dùng trên VTC" thì **chưa được thử với nhân vật
  thật trên VTC**: hãy thử bằng nhân vật phụ trước.
- Plugin dùng chung giới hạn gửi lệnh lên máy chủ với Silkbot (khoảng 4 lệnh mỗi giây), nên không làm nhân vật bị
  ngắt kết nối vì gửi quá nhiều.

Ký hiệu: ✅ đã dùng trên VTC · 🧪 chưa thử trên VTC · ⚠️ có phần chưa chạy trên Silkbot hoặc viết cho máy chủ khác

## Học viện

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrAcademy** | ✅ **Nuôi học viên tự động**: chọn / tạo nhân vật học viên, đưa nhân vật đến chủ PT theo cấp, tự tốt nghiệp.<br><br>**Chuẩn bị (Manager):** dùng chung một Profile cho các tài khoản học viên, để trống ô Character, tắt "Auto select character". Trong Silkbot, tab Chung: tắt **Auto Char Select**.<br><br>**Cách dùng:**<br>1. Tích **Enabled Academy**.<br>2. Màn hình chọn nhân vật: **Select (if level < 40)** chọn nhân vật dưới cấp 40 có cấp cao nhất (ví dụ 36, 1, 1, 1 → chọn nhân vật cấp 36); **Select (if level 40~50 and has academy)** chọn nhân vật 40-50 còn trong học viện; **Delete (if level 40~50)** xóa nhân vật 40-50 (mặc định tắt, cẩn thận).<br>3. **Create characters**: tạo nhân vật mới khi không còn nhân vật dưới cấp 40 (tối đa 4 nhân vật). Đặt tên bằng **Custom Nickname** + **Number sequence**, chọn chủng tộc ở **Custom Race**.<br>4. **If Level** (4 dòng): chọn điều kiện cấp (`<`, `<=`, `=`, `>`, `>=` hoặc `between` A và B), rồi tích việc cần làm:<br>• **Return town/Out party**: dùng cuộn về thành, chờ 10 giây, rời PT; chỗ đứng trong thành thành chỗ luyện, để bot không chạy đi.<br>• **Leader name**: xin vào PT của người này qua Party Matching; không thấy thì 20 giây tìm lại một lần, không giới hạn (chờ được cả khi chủ PT đăng nhập lại).<br>• **Reverse scroll to Leader**: dùng cuộn dịch chuyển đến chủ PT; chỗ đến thành chỗ luyện mới.<br>Mỗi dòng chạy một lần cho mỗi nhân vật. Nhiều dòng cùng đúng một cấp thì dòng có khoảng cấp hẹp nhất được chạy.<br>5. **Auto graduate level 40** (mặc định bật): đến cấp 40 nhân vật tự bấm tốt nghiệp; 1 phút sau Silkbot đóng game và tự tắt, **không đăng nhập lại**. **Auto graduate level 65**: chưa hoạt động.<br><br>Các dòng If Level và tốt nghiệp **chỉ chạy khi Start Bot đang chạy**. Cài đặt tự lưu sau 2 giây. |

## Nhân vật, túi đồ, kho

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrCreateCharacter** | ✅ **Tạo đủ nhân vật mới và vào mỗi nhân vật một lần** (nhân vật mới có x2 EXP sau 12 giờ).<br><br>**Chuẩn bị (Manager):** dùng một Profile riêng, để trống ô Character, tích **Go clientless (không mở game)** cho nhanh, để **Reconnect on disconnect** bật.<br><br>**Cách dùng:**<br>1. Điền **Prefix** (tiền tố), **Number** (số bắt đầu), **Digits** (số chữ số, tối thiểu 2), **Suffix** (hậu tố, có thể bỏ trống), chọn **Race** CH / EU. Tên = tiền tố + số + hậu tố, tối đa 12 ký tự, chỉ chữ không dấu và số.<br>2. Tích **Enabled** rồi bấm **Save**. Chưa bấm Save thì không có gì thay đổi. Cài đặt tên là **Sample**, dùng chung cho mọi tài khoản.<br>3. Bấm Start trong Manager. Plugin tạo đủ các chỗ trống (tối đa 4 nhân vật). Tên đã có người dùng thì thử số tiếp theo, tối đa 20 lần. Mỗi số đã dùng thì số tự tăng thêm 1.<br>4. Sau đó plugin vào lần lượt từng nhân vật vừa tạo: 10 giây, dùng cuộn về thành, thoát, tự đăng nhập lại cho nhân vật tiếp theo. Nhân vật cũ của tài khoản không bị đụng tới, không vào trùng nhân vật.<br>5. Xong hết thì Silkbot tự tắt, **không đăng nhập lại**.<br><br>Khi plugin bật, Silkbot không tự chọn nhân vật đầu tiên ở profile đó nữa, để plugin tự chọn. |
| **TrAutoConfig** | 🧪 **Chép cài đặt từ nhân vật này sang nhân vật khác.**<br>1. **Source**: nhân vật nguồn; **Destination**: nhân vật đích (hoặc gõ tên mới vào **or new name**).<br>2. Tích phần cần chép: cài đặt chính (.json), bộ lọc nhặt đồ, các profile phụ.<br>3. Bấm **Copy Settings -->**. Kết quả hiện ở dòng **Status**. |
| **TrInventoryManager** | 🧪 **Sắp xếp túi đồ và kho cá nhân** theo nhóm đồ.<br>1. Tab **Dashboard**: bấm **Quick Sort Inventory** (túi) hoặc **Quick Sort Storage** (kho, phải đang mở kho ở NPC).<br>2. Muốn xem trước: tab **Inventory** / **Storage** > **Preview Sort** (không gửi gì lên máy chủ), rồi **Start Sort**; **Cancel** để dừng.<br>3. Thứ tự nhóm đồ chỉnh ở **Sorting Rules** (Move Up / Move Down / Enable / Disable), bấm **Save Rules**. |
| **TrAutoPetClock** | 🧪 **Tự gia hạn thú nhặt đồ (Pick Pet)** bằng đồng hồ có trong túi.<br>1. Tích **Enable automatic monitoring**.<br>2. Chọn: hồi sinh thú hết hạn (**Revive expired**), gia hạn thú sắp hết hạn (**Extend pets near expiration**) và số giờ báo trước (**Near-expiry threshold**).<br>3. **Clock priority**: loại đồng hồ dùng trước. **Test Pets Now** để kiểm tra ngay.<br>⚠️ Silkbot chưa cho plugin đọc thông tin thú nuôi, nên phần này có thể chưa chạy. |
| **TrDevilAwakener** | 🧪 **Tự cường hóa Devil's Spirit** bằng cuộn Awakening đến mức mong muốn.<br>1. Chọn Devil ở **Selected Devil** (bấm **Refresh Devils**) hoặc tích **Only use equipped Devil**.<br>2. **Target enhancement**: mức cần đạt (+1 đến +10). **Maximum scrolls**: số cuộn tối đa, hoặc tích **Use all available scrolls**.<br>3. Bấm **Start Awakening**; **Stop** để dừng. |
| **TrExchangeManager** | 🧪 **Tự nhận lời giao dịch** từ người chơi tin cậy.<br>1. Thêm tên người chơi bằng **Add Player**.<br>2. Tùy chọn: **Accept all nearby guild members** (nhận cả thành viên bang ở gần), **Reject unauthorized requests** (từ chối người lạ).<br>3. **Item Filters**: đồ được phép nhận. Bấm **Save Settings**. |
| **TrPvpHelper** | 🧪 **Đổi vũ khí, khiên và nhóm kỹ năng khi PvP.**<br>1. Tích **Enable**.<br>2. Ở mỗi ô **WEAPON**: chọn vũ khí và kỹ năng kích hoạt (**Trigger skill**); khi bot dùng kỹ năng đó, plugin đổi sang vũ khí này.<br>3. **SHIELD**: chọn khiên dùng chung. Bấm lưu cài đặt. |
| **TrWheelManager** | 🧪 **Tự quay chỉ số trang bị** (Fate, Fortune, Pen).<br>1. Chọn tab **Fate**, **Fortune** hoặc **Pen**.<br>2. Ở **Item Setup**: chọn món đồ và các dòng chỉ số xanh cần đạt (**Target blue lines**).<br>3. Bấm **Add Item to Queue**; plugin quay đến khi đạt. **STOP** để dừng. |

## Săn unique và phó bản

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrAutoUnique** | 🧪⚠️ **Săn unique** theo danh sách và đường đi đã lưu.<br>1. Tab **Unique Manager**: thêm unique (**Add Unique** / **Scan Nearby**), gán đường đi bằng tọa độ (**Edit Coordinates**, **Capture Current**).<br>2. Tab **Hunt Settings**: thời gian chờ nhặt đồ, giới hạn thời gian săn, các tùy chọn tự động.<br>3. Tab **Dashboard**: **Start Monitoring** để bắt đầu theo dõi, **Stop Current Hunt** để dừng.<br>⚠️ Đường đi bằng script phBot không chạy trên Silkbot; hãy dùng đường đi bằng tọa độ. |
| **TrJupiter** | 🧪 **Săn unique trong Jupiter Temple.**<br>1. Đặt **Range** (tầm tìm), **Kill** (thời gian đánh), **No-unq** (thời gian chờ khi không có unique).<br>2. Tích **Auto-use scrolls** nếu muốn dùng cuộn.<br>3. Bấm **Enable** để chạy, **Standby** để tạm chờ, **Stop** để dừng; **Save** / **Load** để lưu cài đặt. |
| **TrUniqueNotifier** | 🧪 **Báo cho đồng đội khi unique xuất hiện** gần nhân vật.<br>1. Gõ tên người nhận (nhiều người: cách nhau bằng dấu phẩy) rồi thêm vào danh sách.<br>2. Tích gửi vào chat PT và / hoặc chat bang nếu muốn.<br>3. Lưu cài đặt. Khi unique xuất hiện, plugin gửi tin "Unique [tên] is HERE". |
| **TrSereness** | 🧪 **Tránh chiêu hóa đá của boss**: khi boss tung chiêu, nhân vật tạm chạy ra xa rồi quay lại.<br>1. Tích **Enable plugin**, gõ **Boss name**.<br>2. **Move distance**: khoảng chạy ra; **Resume delay**: thời gian chờ trước khi đánh lại.<br>3. Bấm **Save Settings**. |
| **TrAutoHWT** | 🧪⚠️ **Đi phó bản HWT** một mình hoặc theo PT.<br>1. Chọn **Solo**, **Party Leader** hoặc **Party Member** (thành viên tích **Armed**).<br>2. Chọn đường đến cổng (**Gate Route**), số lượt (**Runs**), độ khó (**Difficulty**).<br>3. Bấm **Leader Start** hoặc **Start From Gate**; **Stop** để dừng.<br>⚠️ Tạo đường đi, đổi profile và chạy script phBot chưa có trên Silkbot: một số bước sẽ không chạy. |
| **TrShadow** | 🧪 **Phó bản Shadow**: tự vào, triệu hồi, nhặt đồ và ra.<br>1. Đặt **Summon Count**, **No Unique Timeout**, **Restart Delay**.<br>2. Bấm **START CYCLE**; **STOP CYCLE** để dừng. Có các nút làm tay từng bước (**Start Dungeon**, **Summon Once**, **Exit**). |

## Buôn bán và đồ sự kiện

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrCaravan** | 🧪⚠️ **Chạy buôn (Caravan / Job)** theo lịch.<br>1. Bấm **ENABLE PLUGIN**, chọn vai trò (**Thief / Hunter / Trader**), hàng buôn (**Goods item**), bộ đồ job (**Job suit**), số thùng tối thiểu (**Min boxes**).<br>2. **Run at**: giờ chạy. Bấm **Save**, rồi **START**; **STOP** để dừng.<br>⚠️ Chạy script phBot, reverse return và đọc thú nuôi chưa có trên Silkbot. |
| **TrAutoTrade** | 🧪⚠️ **Tự bán hàng buôn ở NPC** theo từng thành và chạy script đường đi đi kèm.<br>1. Chọn NPC, ghi lại các bước bấm (**Cap Open Npc**, **Cap Sell Goods**...), bấm **Add/Update** để lưu thành một lệnh.<br>2. Ghép **Town / Command / Script**, đặt **Limit Trade**, bấm **Auto Start**.<br>⚠️ Plugin này bấm chuột vào cửa sổ game: Silkbot chưa cho plugin dùng cửa sổ game, nên phần này chưa chạy. |
| **TrEventAutomation** | 🧪 **Đổi đồ sự kiện ở Event So-Ok** và mở Silkroad Box.<br>1. Chọn **Event item**.<br>2. Bấm **Start Automatic**; **Stop** để dừng. **Open Silkroad Box** để mở hộp. |
| **TrSilkroadBox** | 🧪⚠️ **Mở Silkroad Box** trong túi.<br>1. Chọn trang túi (**Inventory page**), thứ tự mở và khoảng chờ (**Opening delay**).<br>2. Bấm **Start Opening**; **Stop** để dừng.<br>⚠️ Phần **iSRO Purchase & Open** (mua bằng F10) chỉ dành cho máy chủ iSRO. |
| **TrMagicPop** | 🧪 **Quay Magic Pop** tự động.<br>1. Chọn loại quay (**Normal / PREM Pop Type**), **Delay**, số vòng (**Stop after cycles**, 0 = không dừng).<br>2. Bấm **START**; **STOP** để dừng; **SEND ONE** để quay một lần. |
| **TrShining** | 🧪⚠️ **Tự ghép đá (lightstone)**: tự tìm đá Blue / Black trong túi.<br>Bấm **Start Crafting**, chỉnh tốc độ ở **Speed (ms)**; **Stop** để dừng.<br>⚠️ Viết cho máy chủ iSRO. |

## Điều khiển, thông báo, nhóm

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrControl** | 🧪⚠️ **Điều khiển các nhân vật bằng chat trong game**: chủ PT gõ lệnh, các nhân vật làm theo.<br>1. Thêm tên chủ PT vào **Party Leaders** (bấm **Add**).<br>2. Chủ PT gõ lệnh vào chat, ví dụ `START`, `STOP`, `TRACE`, `NOTRACE`, `SETPOS`, `RETURN`, `SIT`, `ZERK`, `GETOUT`, `DC`. Danh sách đầy đủ và ví dụ có ở **Command Reference** trong cửa sổ plugin.<br>⚠️ Các lệnh đổi profile, sắp xếp túi, chat Global, gửi thư chưa chạy trên Silkbot. |
| **TrNotify** | 🧪 **Gửi thông báo về Telegram / Discord**: chết, bot dừng, bị tấn công, hết bình HP/MP, tin nhắn riêng, unique xuất hiện...<br>1. Nhập **Telegram token** + **Telegram chat id**, và / hoặc **Discord webhook**.<br>2. Tích các sự kiện muốn nhận ở **Events**, đặt **Cooldown** (giây giữa hai tin).<br>3. Bấm **Save**, rồi **Send Test** để thử. |
| **TrAutoGS** | 🧪⚠️ **Kho bang theo lượt**: các nhân vật trong PT lần lượt chạy script kho bang.<br>1. Chọn script (**Guild storage script**), thời gian chờ mỗi nhân vật (**Timeout**).<br>2. Bấm **Start Mission**; **Stop Mission** để dừng.<br>⚠️ Chạy script phBot chưa có trên Silkbot. |

## Công cụ

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **PacketLogger** | ✅ **Ghi gói tin** khi bạn thao tác bằng tay (để báo lỗi hoặc xin thêm chức năng).<br>Tích plugin, làm thao tác trong game, rồi bỏ tích. File ghi ở `User\Logs\Packets`. Gửi file đó kèm giờ thao tác cho người phát triển. |
| **TrPacketTool** | 🧪 **Xem và gửi gói tin** (dành cho người hiểu gói tin).<br>Tích **Show Client / Server packets** để xem; dùng danh sách **Filter** để chỉ hiện (**Only Show**) hoặc ẩn (**Don't show**) một số opcode. Gửi gói tin bằng **Inject To Client / Server**.<br>⚠️ Gửi gói tin sai có thể làm nhân vật bị ngắt kết nối. |
| **TrScriptHelper** | 🧪⚠️ **Ghi lại thao tác với NPC** rồi phát lại.<br>1. Bấm bắt đầu ghi, bấm vào NPC và làm các bước trong game, rồi lưu bản ghi.<br>2. Chọn bản ghi và bấm phát lại.<br>⚠️ Gọi bản ghi từ script (`FSH_NPC`) là lệnh của script phBot, chưa chạy trên Silkbot. |

## Chưa dùng được trên Silkbot / VTC

| Plugin | Lý do |
|---|---|
| **TrSpeedSpear** | ⚠️ Bấm phím vào cửa sổ game: Silkbot chưa cho plugin dùng cửa sổ game. |
| **TrTarget** | ⚠️ Bấm phím vào cửa sổ game: Silkbot chưa cho plugin dùng cửa sổ game. |
| **TrAutoCaptcha** | ⚠️ Dành cho máy chủ dùng MaxiGuard; VTC không dùng. |
| **TrSroRAutoTrade** | ⚠️ Viết cho máy chủ SRO-R (giao diện tiếng Thổ Nhĩ Kỳ), dùng script phBot. |

## Báo lỗi

Gửi cho người phát triển: tên plugin, giờ xảy ra, file log của nhân vật (`User\Logs\<profile>-<nhân vật>`) và,
nếu được yêu cầu, file của **PacketLogger**.
