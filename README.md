# Plugin cho Silkbot

Các plugin mở rộng cho Silkbot. Bạn chỉ cần tải plugin mình dùng, mỗi plugin là **một file `.py`**.

Danh sách này cũng có trên trang web, có ô tìm kiếm và nút tải từng file: <https://silkbot.pages.dev/plugin>

**Plugin chỉ chạy với tài khoản Silkbot gói PRO.** Gói BASIC không nạp plugin.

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
- Nhiều plugin được viết lại từ plugin phBot. Plugin chưa ghi "đã dùng trên SROVN" thì **chưa được thử với nhân vật
  thật trên SROVN**: hãy thử bằng nhân vật phụ trước.
- Plugin dùng chung giới hạn gửi lệnh lên máy chủ với Silkbot (khoảng 4 lệnh mỗi giây), nên không làm nhân vật bị
  ngắt kết nối vì gửi quá nhiều.

Ký hiệu: ✅ đã dùng trên SROVN · 🧪 chưa thử trên SROVN · ⚠️ có phần chưa chạy trên Silkbot hoặc viết cho máy chủ khác

## Học viện

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrAcademy** | ✅ **Nuôi học viên tự động**: chọn / tạo nhân vật học viên, đưa nhân vật đến chủ PT theo cấp, tự tốt nghiệp.<br><br>**Chuẩn bị (Manager):** dùng chung một Profile cho các tài khoản học viên, để trống ô Character, tắt "Auto select character". Trong Silkbot, tab Chung: tắt **Auto Char Select**.<br><br>**Cách dùng:**<br>1. Tích **Enabled Academy**.<br>2. Màn hình chọn nhân vật: **Select (if level < 40)** chọn nhân vật dưới cấp 40 có cấp cao nhất (ví dụ 36, 1, 1, 1 → chọn nhân vật cấp 36); **Select (if level 40~50 and has academy)** chọn nhân vật 40-50 còn trong học viện; **Delete (if level 40~50)** xóa nhân vật 40-50 (mặc định tắt, cẩn thận).<br>3. **Create characters**: tạo nhân vật mới khi không còn nhân vật dưới cấp 40 (tối đa 4 nhân vật). Đặt tên bằng **Custom Nickname** + **Number sequence**, chọn chủng tộc ở **Custom Race**.<br>4. **If Level** (4 dòng): chọn điều kiện cấp (`<`, `<=`, `=`, `>`, `>=` hoặc `between` A và B), rồi tích việc cần làm:<br>• **Return town/Out party**: dùng cuộn về thành, chờ 10 giây, rời PT; chỗ đứng trong thành thành chỗ luyện, để bot không chạy đi.<br>• **Leader name**: xin vào PT của người này qua Party Matching; không thấy thì 20 giây tìm lại một lần, không giới hạn (chờ được cả khi chủ PT đăng nhập lại).<br>• **Reverse scroll to Leader**: dùng cuộn dịch chuyển đến chủ PT; chỗ đến thành chỗ luyện mới.<br>Mỗi dòng chạy một lần cho mỗi nhân vật. Nhiều dòng cùng đúng một cấp thì dòng có khoảng cấp hẹp nhất được chạy.<br>5. **Auto graduate level 40** (mặc định bật): đến cấp 40 nhân vật tự bấm tốt nghiệp; 1 phút sau Silkbot đóng game và tự tắt, **không đăng nhập lại**. **Auto graduate level 65**: chưa hoạt động.<br><br>Các dòng If Level và tốt nghiệp **chỉ chạy khi Start Bot đang chạy**. Cài đặt tự lưu sau 2 giây. |

## Nhân vật, túi đồ, kho

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrCreateCharacter** | ✅ **Tạo đủ nhân vật mới và vào mỗi nhân vật một lần** (nhân vật mới có x2 EXP sau 12 giờ).<br><br>**Chuẩn bị (Manager):** dùng một Profile riêng, để trống ô Character, tích **Go clientless (không mở game)** cho nhanh, để **Reconnect on disconnect** bật.<br><br>**Cách dùng:**<br>1. Điền **Prefix** (tiền tố), **Number** (số bắt đầu), **Digits** (số chữ số, tối thiểu 2), **Suffix** (hậu tố, có thể bỏ trống), chọn **Race** CH / EU. Tên = tiền tố + số + hậu tố, tối đa 12 ký tự, chỉ chữ không dấu và số.<br>2. Tích **Enabled** rồi bấm **Save**. Chưa bấm Save thì không có gì thay đổi. Cài đặt tên là **Sample**, dùng chung cho mọi tài khoản.<br>3. Bấm Start trong Manager. Plugin tạo đủ các chỗ trống (tối đa 4 nhân vật). Tên đã có người dùng thì thử số tiếp theo, tối đa 20 lần. Mỗi số đã dùng thì số tự tăng thêm 1.<br>4. Sau đó plugin vào lần lượt từng nhân vật vừa tạo: 10 giây, dùng cuộn về thành, thoát, tự đăng nhập lại cho nhân vật tiếp theo. Nhân vật cũ của tài khoản không bị đụng tới, không vào trùng nhân vật.<br>5. Xong hết thì Silkbot tự tắt, **không đăng nhập lại**.<br><br>Khi plugin bật, Silkbot không tự chọn nhân vật đầu tiên ở profile đó nữa, để plugin tự chọn. |
| **TrCopyPickup** | 🧪 **Chép đánh dấu nhặt / bán / cất đồ sang nhân vật khác**: đánh dấu xong ở một nhân vật rồi chép cho cả team, khỏi phải lọc lại từng nhân vật.<br><br>**Chép những gì:** các đánh dấu ở **Vật Phẩm > Lọc vật phẩm**: nhặt, pet nhặt, bán, cất kho, lấy kho, gửi / lấy kho guild, số lượng lấy, nhặt tối đa. Tab **Cài đặt nhặt đồ** và danh sách mua ở **Cửa Hàng** không chép (mỗi nhân vật tự cài).<br><br>**Cách dùng:**<br>1. Mở plugin ở Silkbot của nhân vật đã đánh dấu xong (dòng **Nguồn** hiện tên nhân vật đó).<br>2. Chọn **Profile**: danh sách bên trái hiện các nhân vật của profile đó.<br>3. Chọn nhân vật rồi bấm **Thêm >** (hoặc **Thêm hết**) để đưa sang ô **Sẽ chép sang**. Mỗi lần chỉ chép cho các nhân vật của một profile; muốn chép sang profile khác thì đổi profile rồi chép lại.<br>4. Bấm **Chép đánh dấu nhặt đồ**, rồi bấm lần nữa trong 5 giây để xác nhận. Kết quả từng nhân vật hiện ở ô **Kết quả**.<br><br>Chỉ phần đánh dấu trong file cài đặt của nhân vật đích bị thay; mọi cài đặt khác và profile giữ nguyên (không sao lưu). Nhân vật đích đang chạy Silkbot thì nhận ngay, không cần tắt mở.<br><br>**Cần Silkbot bản mới hơn 1.3.0.** |
| **TrAutoConfig** | 🧪 **Chép cài đặt từ nhân vật này sang nhân vật khác.**<br>1. **Source**: nhân vật nguồn; **Destination**: nhân vật đích (hoặc gõ tên mới vào **or new name**).<br>2. Tích phần cần chép: cài đặt chính (.json), bộ lọc nhặt đồ, các profile phụ.<br>3. Bấm **Copy Settings -->**. Kết quả hiện ở dòng **Status**. |
| **TrInventoryManager** | 🧪 **Sắp xếp túi đồ và kho cá nhân** theo nhóm đồ.<br>1. Tab **Dashboard**: bấm **Quick Sort Inventory** (túi) hoặc **Quick Sort Storage** (kho, phải đang mở kho ở NPC).<br>2. Muốn xem trước: tab **Inventory** / **Storage** > **Preview Sort** (không gửi gì lên máy chủ), rồi **Start Sort**; **Cancel** để dừng.<br>3. Thứ tự nhóm đồ chỉnh ở **Sorting Rules** (Move Up / Move Down / Enable / Disable), bấm **Save Rules**. |
| **TrAutoPetClock** | 🧪 **Tự gia hạn thú nhặt đồ (Pick Pet)** bằng đồng hồ có trong túi.<br>1. Tích **Enable automatic monitoring**.<br>2. Chọn: hồi sinh thú hết hạn (**Revive expired**), gia hạn thú sắp hết hạn (**Extend pets near expiration**) và số giờ báo trước (**Near-expiry threshold**).<br>3. **Clock priority**: loại đồng hồ dùng trước. **Test Pets Now** để kiểm tra ngay.<br>⚠️ Silkbot chưa cho plugin đọc thông tin thú nuôi, nên phần này có thể chưa chạy. |
| **TrDevilAwakener** | 🧪 **Tự cường hóa Devil's Spirit** bằng cuộn Awakening đến mức mong muốn.<br>1. Chọn Devil ở **Selected Devil** (bấm **Refresh Devils**) hoặc tích **Only use equipped Devil**.<br>2. **Target enhancement**: mức cần đạt (+1 đến +10). **Maximum scrolls**: số cuộn tối đa, hoặc tích **Use all available scrolls**.<br>3. Bấm **Start Awakening**; **Stop** để dừng.<br>Silkbot đã có sẵn chức năng này (kèm tự dùng skill) ở tab **Bảo Vệ > Thần Quỷ**: nên dùng tab đó, không bật cả hai cùng lúc. |
| **TrExchangeManager** | 🧪 **Tự nhận lời giao dịch** từ người chơi tin cậy (giao diện tiếng Việt).<br>1. Thêm tên người chơi bằng **Thêm người**.<br>2. Tùy chọn: **Nhận lời mọi người cùng guild ở gần**, **Từ chối người lạ**, **Tự Xác nhận + Đồng ý khi người kia xác nhận** (người tin cậy bấm Xác nhận thì plugin tự Xác nhận rồi Đồng ý, kể cả khi mình không bỏ đồ vào).<br>3. **Đồ tự đưa**: món đồ plugin tự bỏ vào khi người tin cậy mở trao đổi (tối đa 12 ô); **Chép sang NV khác** chép danh sách này cho nhân vật khác. Người tin cậy cũng có thể nhắn riêng `EXC <tên món>` rồi gửi trao đổi.<br>4. Bấm **Lưu cài đặt**. |
| **TrPvpHelper** | 🧪 **Đổi vũ khí, khiên và nhóm kỹ năng khi PvP.**<br>1. Tích **Enable**.<br>2. Ở mỗi ô **WEAPON**: chọn vũ khí và kỹ năng kích hoạt (**Trigger skill**); khi bot dùng kỹ năng đó, plugin đổi sang vũ khí này.<br>3. **SHIELD**: chọn khiên dùng chung. Bấm lưu cài đặt. |
| **TrWheelManager** | 🧪 **Tự quay chỉ số trang bị** (Fate, Fortune, Pen).<br>1. Chọn tab **Fate**, **Fortune** hoặc **Pen**.<br>2. Ở **Item Setup**: chọn món đồ và các dòng chỉ số xanh cần đạt (**Target blue lines**).<br>3. Bấm **Add Item to Queue**; plugin quay đến khi đạt. **STOP** để dừng. |

## Săn unique và phó bản

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **TrAutoUnique** | 🧪⚠️ **Săn unique** theo danh sách và đường đi đã lưu.<br>1. Tab **Unique Manager**: thêm unique (**Add Unique** / **Scan Nearby**), gán đường đi bằng tọa độ (**Edit Coordinates**, **Capture Current**).<br>2. Tab **Hunt Settings**: thời gian chờ nhặt đồ, giới hạn thời gian săn, các tùy chọn tự động.<br>3. Tab **Dashboard**: **Start Monitoring** để bắt đầu theo dõi, **Stop Current Hunt** để dừng.<br>⚠️ Đường đi bằng script phBot không chạy trên Silkbot; hãy dùng đường đi bằng tọa độ. |
| **TrJupiter** | 🧪 **Săn unique trong Jupiter Temple.**<br>1. Đặt **Range** (tầm tìm), **Kill** (thời gian đánh), **No-unq** (thời gian chờ khi không có unique).<br>2. Tích **Auto-use scrolls** nếu muốn dùng cuộn.<br>3. Bấm **Enable** để chạy, **Standby** để tạm chờ, **Stop** để dừng; **Save** / **Load** để lưu cài đặt. |
| **TrUniqueNotifier** | 🧪 **Báo cho đồng đội khi unique xuất hiện** gần nhân vật.<br>1. Gõ tên người nhận (nhiều người: cách nhau bằng dấu phẩy) rồi thêm vào danh sách.<br>2. Tích gửi vào chat PT và / hoặc chat bang nếu muốn.<br>3. Lưu cài đặt. Khi unique xuất hiện, plugin gửi tin "Unique [tên] is HERE". |
| **TrBattleofInfinity** | 🧪 **Vô Cực Chiến Trường (Battle of Infinity)**: tự đăng ký ở Arena Manager, biến hình, đánh các ải, nhặt thưởng, lặp lại đến khi hết lượt trong ngày.<br><br>**Chuẩn bị:** chọn botbase **Training**; cho nhân vật đứng gần NPC **Arena Manager** trong thành (bên ngoài đấu trường), vào đúng giờ đăng ký của máy chủ.<br><br>**Cách dùng:**<br>1. Tích một ô theo cấp nhân vật: **Solo Level** (đi một mình) hoặc **Party Level** (đi theo PT) của khoảng cấp 71-80, 81-90, 91-100 hoặc 101-110.<br>2. Tích quái sẽ biến hình thành, ở cùng hàng đó: cột **(A)** hoặc cột **(B)**.<br>3. **Attack Radius**: tầm đánh (mặc định 40). Đi PT: **Wait for ... party members** là số thành viên phải vào xong mới bắt đầu (không tính nhân vật này).<br>4. Tùy chọn: **Change to party mode when solo is complete** (xong lượt solo thì chuyển sang đi PT); **Return and start bot when finished** (hết lượt thì dùng cuộn về thành rồi Start Bot để train tiếp); **Terminate Bot when finished** (hết lượt thì tắt Silkbot, không đăng nhập lại); **Always Use Highest Skills** (luôn dùng skill mạnh nhất của dạng biến hình); **Select Random Target** (chọn mục tiêu ngẫu nhiên).<br>5. Bấm **Start**; **Stop** để dừng. Dòng **Current Stage** hiện ải đang đánh.<br><br>Gọi từ script ra bãi / script thành: `BOI,solo,A` hoặc `BOI,party,B`.<br>Hai ô **Party mode profile** và **Training profile** chưa có tác dụng trên Silkbot. Khi nhặt thưởng plugin tạm dời khu vực luyện vào đấu trường, xong thì trả lại chỗ cũ. |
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
| **TrQuickAction** | 🧪 **Nút bấm nhanh các thao tác trong game**: X2HH, ngựa, cuộn về thành, cuộn Reverse, pet, Thần Quỷ. Dùng được cả khi chạy clientless (không mở game) và khi bot đang chạy.<br><br>**Các nút:**<br>• **X2HH**: **Bật X2HH** / **Tắt X2HH**; bên cạnh hiện đang bật hay đang tắt và giờ EXP còn lại của X2HH như trong game (ví dụ "Đang BẬT · EXP 597 phút (hôm qua 297 + hôm nay 300) · lúc 00:27"). Con số được cập nhật mỗi khi đăng nhập, dịch chuyển hoặc bật / tắt X2HH; giữa các lần đó plugin tạm trừ khi nhân vật đánh quái hoặc bị đánh (hiện dấu ~ và "tạm tính"), có thể lệch vài phút so với game. Sau khi bấm, plugin chờ server xác nhận (tối đa 25 giây).<br>• **Ngựa**: **Lên ngựa** (dùng ngựa trong túi) / **Xuống ngựa**; **Cưỡi Fellow** (Fellow phải đang được gọi ra và đứng trong 5 m).<br>• **Về thành**: **Dùng cuộn về thành**.<br>• **Reverse**: **Điểm về thành** (nơi dùng cuộn về thành lần trước), **Nơi chết**, hoặc chọn một thành viên trong danh sách rồi bấm **Tới thành viên PT**.<br>• **Pet**: **Gọi / Cất pet tấn công**, **Gọi / Cất Fellow**.<br>• **Thần Quỷ**: **Dùng skill Thần Quỷ ngay** (phải đang đeo Thần Quỷ; vẫn theo các giới hạn an toàn của tab Bảo Vệ > Thần Quỷ).<br><br>Nút nào chưa dùng được thì bị mờ (không có cuộn trong túi, đang ở trong thành, chưa vào game...). Kết quả mỗi lần bấm hiện ở **Nhật ký thao tác** ngay trong cửa sổ plugin.<br><br>**Giới hạn để không bị ngắt kết nối:** mỗi nút 3 giây bấm một lần, cả bảng tối đa 20 lần một phút; X2HH 25 giây một lần; gọi / cất pet 30 giây một lần. Bấm quá thì các nút mờ đi và nhật ký báo phải chờ bao lâu.<br><br>**Cần Silkbot mới hơn bản 1.2.0** cho các nút X2HH và nút Thần Quỷ: ở bản 1.2.0 trở về trước X2HH hiện "Chưa biết" và hai phần này chưa chạy; các nút khác dùng bình thường. |
| **TrControl** | 🧪⚠️ **Điều khiển các nhân vật bằng chat trong game**: chủ PT gõ lệnh, các nhân vật làm theo.<br>1. Thêm tên chủ PT vào **Party Leaders** (bấm **Add**).<br>2. Chủ PT gõ lệnh vào chat, ví dụ `START`, `STOP`, `TRACE`, `NOTRACE`, `SETPOS`, `RETURN`, `SIT`, `ZERK`, `GETOUT`, `DC`. Danh sách đầy đủ và ví dụ có ở **Command Reference** trong cửa sổ plugin.<br>⚠️ Các lệnh đổi profile, sắp xếp túi, chat Global, gửi thư chưa chạy trên Silkbot. |
| **TrNotify** | 🧪 **Gửi thông báo về Telegram / Discord**: chết, bot dừng, bị tấn công, hết bình HP/MP, tin nhắn riêng, unique xuất hiện...<br>1. Nhập **Telegram token** + **Telegram chat id**, và / hoặc **Discord webhook**.<br>2. Tích các sự kiện muốn nhận ở **Events**, đặt **Cooldown** (giây giữa hai tin).<br>3. Bấm **Save**, rồi **Send Test** để thử. |
| **TrAutoGS** | 🧪⚠️ **Kho bang theo lượt**: các nhân vật trong PT lần lượt chạy script kho bang.<br>1. Chọn script (**Guild storage script**), thời gian chờ mỗi nhân vật (**Timeout**).<br>2. Bấm **Start Mission**; **Stop Mission** để dừng.<br>⚠️ Chạy script phBot chưa có trên Silkbot. |

## Công cụ

| Plugin | Hướng dẫn sử dụng |
|---|---|
| **PacketLogger** | ✅ **Ghi gói tin** khi bạn thao tác bằng tay (để báo lỗi hoặc xin thêm chức năng).<br>Tích plugin, làm thao tác trong game, rồi bỏ tích. File ghi ở `User\Logs\Packets`. Gửi file đó kèm giờ thao tác cho người phát triển. |
| **TrPacketTool** | 🧪 **Xem và gửi gói tin** (dành cho người hiểu gói tin).<br>Tích **Show Client / Server packets** để xem; dùng danh sách **Filter** để chỉ hiện (**Only Show**) hoặc ẩn (**Don't show**) một số opcode. Gửi gói tin bằng **Inject To Client / Server**.<br>⚠️ Gửi gói tin sai có thể làm nhân vật bị ngắt kết nối. |
| **TrScriptCommands** | 🧪 **Thêm lệnh cho script và ghi lệnh bấm NPC (CustomNPC)**: dành cho script lấy từ phBot có dùng các lệnh của plugin ScriptCommands.<br><br>**Ghi một lệnh bấm NPC** (phải đang mở game, không ghi được khi clientless):<br>1. Gõ tên lệnh vào **Save Name**, bấm **Start Recording**.<br>2. Trong game bấm vào NPC và làm hết các bước cần làm (mua, nhận đồ, dịch chuyển...).<br>3. Bấm **Stop Recording**. Lệnh được lưu vào `User\Scripts\CustomNPC.json`.<br>4. Trong script viết một dòng `CustomNPC,tên lệnh`: Silkbot gửi lại đúng các bước đó, bot không bị dừng. Sau bảo trì Silkbot tự tìm lại NPC đó (cùng loại, cách chỗ cũ dưới 10 m).<br>**Saved Cmds**: xem các lệnh đã lưu; **Delete Cmd**: xóa lệnh đang chọn; **Show Packets**: xem các bước của lệnh đang chọn. File `CustomNPC.json` của phBot chép vào `User\Scripts` là dùng được.<br><br>**Lệnh thêm cho script** (script ra bãi, script thành, script Trade; không dùng trong script LHKG; gõ đúng chữ hoa, chữ thường):<br>• `LeaveParty`: rời PT.<br>• `StartTrace,tên người chơi`: dừng bot và trace theo người đó.<br>• `StartBot,in,5` hoặc `StartBot,at,05:30`: dừng bot, 5 phút sau / đến 05:30 thì chạy lại.<br>• `StopStart`: dừng bot rồi chạy lại sau 1 giây.<br>• `CloseBot`, `CloseBot,in,5`, `CloseBot,at,05:30`: tắt Silkbot ngay / sau 5 phút / lúc 05:30, không đăng nhập lại.<br>• `SetScript,file.txt`: đổi script ra bãi của Training (file trong `User\Scripts`, hoặc ghi đường dẫn đầy đủ).<br>• `SetArea,tên khu vực`: đổi khu vực luyện.<br>• `RemoveSkill,tên skill`: hủy một buff đang chạy.<br>• `ExchangePlayer,tên`: mời giao dịch một thành viên PT đứng trong 20 m.<br>• `Notification,tiêu đề,nội dung`, `NotifyList,nội dung`: ghi một dòng thông báo vào log; `PlaySound,file.wav`: phát âm thanh.<br><br>Hai lệnh `CustomNPC` và `Drop,tên vật phẩm` là lệnh có sẵn của Silkbot: script chạy được cả khi không bật plugin này; plugin chỉ cần để **ghi** lệnh CustomNPC và cho các lệnh ở danh sách trên. |

## Chưa dùng được trên Silkbot / SROVN

| Plugin | Lý do |
|---|---|
| **TrSpeedSpear** | ⚠️ Bấm phím vào cửa sổ game: Silkbot chưa cho plugin dùng cửa sổ game. |
| **TrTarget** | ⚠️ Bấm phím vào cửa sổ game: Silkbot chưa cho plugin dùng cửa sổ game. |
| **TrAutoCaptcha** | ⚠️ Dành cho máy chủ dùng MaxiGuard; SROVN không dùng. |
| **TrSroRAutoTrade** | ⚠️ Viết cho máy chủ SRO-R (giao diện tiếng Thổ Nhĩ Kỳ), dùng script phBot. |

## Báo lỗi

Gửi cho người phát triển: tên plugin, giờ xảy ra, file log của nhân vật (`User\Logs\<profile>-<nhân vật>`) và,
nếu được yêu cầu, file của **PacketLogger**.
