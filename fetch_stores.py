import json
import re
import ssl
import time
import urllib.parse
import urllib.request

# 略過部分政府/舊式伺服器偶發的 SSL 憑證鏈問題，確保雲端腳本穩定執行
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# 全台 22 縣市與 368 鄉鎮市區清單（與 index.html 的 TW_DISTRICTS 完全一致）
TW_DISTRICTS = {
    "台北市": ["中正區", "大同區", "中山區", "松山區", "大安區", "萬華區", "信義區", "士林區", "北投區", "內湖區", "南港區", "文山區"],
    "新北市": ["板橋區", "新莊區", "中和區", "永和區", "土城區", "樹林區", "三峽區", "鶯歌區", "三重區", "蘆洲區", "五股區", "泰山區", "林口區", "八里區", "淡水區", "三芝區", "石門區", "金山區", "萬里區", "汐止區", "瑞芳區", "貢寮區", "平溪區", "雙溪區", "新店區", "深坑區", "石碇區", "坪林區", "烏來區"],
    "基隆市": ["仁愛區", "信義區", "中正區", "中山區", "安樂區", "暖暖區", "七堵區"],
    "桃園市": ["桃園區", "中壢區", "平鎮區", "八德區", "楊梅區", "蘆竹區", "大溪區", "龍潭區", "龜山區", "大園區", "觀音區", "新屋區", "復興區"],
    "新竹市": ["東區", "北區", "香山區"],
    "新竹縣": ["竹北市", "竹東鎮", "新埔鎮", "關西鎮", "湖口鄉", "新豐鄉", "芎林鄉", "橫山鄉", "北埔鄉", "寶山鄉", "峨眉鄉", "尖石鄉", "五峰鄉"],
    "宜蘭縣": ["宜蘭市", "羅東鎮", "蘇澳鎮", "頭城鎮", "礁溪鄉", "壯圍鄉", "員山鄉", "冬山鄉", "五結鄉", "三星鄉", "大同鄉", "南澳鄉"],
    "苗栗縣": ["苗栗市", "頭份市", "竹南鎮", "後龍鎮", "通霄鎮", "苑裡鎮", "卓蘭鎮", "造橋鄉", "西湖鄉", "頭屋鄉", "公館鄉", "銅鑼鄉", "三義鄉", "大湖鄉", "獅潭鄉", "三灣鄉", "南庄鄉", "泰安鄉"],
    "台中市": ["中區", "東區", "南區", "西區", "北區", "北屯區", "西屯區", "南屯區", "太平區", "大里區", "霧峰區", "烏日區", "豐原區", "后里區", "石岡區", "東勢區", "和平區", "新社區", "潭子區", "大雅區", "神岡區", "大肚區", "沙鹿區", "龍井區", "梧棲區", "清水區", "大甲區", "外埔區", "大安區"],
    "彰化縣": ["彰化市", "員林市", "鹿港鎮", "和美鎮", "北斗鎮", "溪湖鎮", "田中鎮", "二林鎮", "線西鄉", "伸港鄉", "福興鄉", "秀水鄉", "花壇鄉", "芬園鄉", "大村鄉", "埔鹽鄉", "埔心鄉", "永靖鄉", "社頭鄉", "二水鄉", "田尾鄉", "埤頭鄉", "芳苑鄉", "大城鄉", "竹塘鄉", "溪州鄉"],
    "南投縣": ["南投市", "埔里鎮", "草屯鎮", "竹山鎮", "集集鎮", "名間鄉", "鹿谷鄉", "中寮鄉", "魚池鄉", "國姓鄉", "水里鄉", "信義鄉", "仁愛鄉"],
    "雲林縣": ["斗六市", "斗南鎮", "虎尾鎮", "西螺鎮", "土庫鎮", "北港鎮", "古坑鄉", "大埤鄉", "莿桐鄉", "林內鄉", "二崙鄉", "崙背鄉", "麥寮鄉", "東勢鄉", "褒忠鄉", "臺西鄉", "元長鄉", "四湖鄉", "口湖鄉", "水林鄉"],
    "嘉義市": ["東區", "西區"],
    "嘉義縣": ["太保市", "朴子市", "布袋鎮", "大林鎮", "民雄鄉", "溪口鄉", "新港鄉", "六腳鄉", "東石鄉", "義竹鄉", "鹿草鄉", "水上鄉", "中埔鄉", "竹崎鄉", "梅山鄉", "番路鄉", "大埔鄉", "阿里山鄉"],
    "台南市": ["中西區", "東區", "南區", "北區", "安平區", "安南區", "永康區", "歸仁區", "新化區", "左鎮區", "玉井區", "楠西區", "南化區", "仁德區", "關廟區", "龍崎區", "官田區", "麻豆區", "佳里區", "西港區", "七股區", "將軍區", "學甲區", "北門區", "新營區", "後壁區", "白河區", "東山區", "六甲區", "下營區", "柳營區", "鹽水區", "善化區", "大內區", "山上區", "新市區", "安定區"],
    "高雄市": ["楠梓區", "左營區", "鼓山區", "三民區", "鹽埕區", "前金區", "新興區", "苓雅區", "前鎮區", "旗津區", "小港區", "鳳山區", "大寮區", "鳥松區", "林園區", "仁武區", "大樹區", "大社區", "岡山區", "路竹區", "橋頭區", "梓官區", "彌陀區", "永安區", "燕巢區", "田寮區", "阿蓮區", "茄萣區", "湖內區", "旗山區", "美濃區", "內門區", "杉林區", "甲仙區", "六龜區", "茂林區", "桃源區", "那瑪夏區"],
    "屏東縣": ["屏東市", "潮州鎮", "東港鎮", "恆春鎮", "萬丹鄉", "長治鄉", "麟洛鄉", "九如鄉", "里港鄉", "鹽埔鄉", "高樹鄉", "萬巒鄉", "內埔鄉", "竹田鄉", "新埤鄉", "枋寮鄉", "新園鄉", "崁頂鄉", "林邊鄉", "南州鄉", "佳冬鄉", "琉球鄉", "車城鄉", "滿州鄉", "枋山鄉", "三地門鄉", "霧臺鄉", "瑪家鄉", "泰武鄉", "來義鄉", "春日鄉", "獅子鄉", "牡丹鄉"],
    "花蓮縣": ["花蓮市", "鳳林鎮", "玉里鎮", "新城鄉", "吉安鄉", "壽豐鄉", "光復鄉", "豐濱鄉", "瑞穗鄉", "富里鄉", "秀林鄉", "萬榮鄉", "卓溪鄉"],
    "台東縣": ["台東市", "成功鎮", "關山鎮", "卑南鄉", "鹿野鄉", "池上鄉", "東河鄉", "長濱鄉", "太麻里鄉", "大武鄉", "綠島鄉", "海端鄉", "延平鄉", "金峰鄉", "達仁鄉", "蘭嶼鄉"],
    "澎湖縣": ["馬公市", "湖西鄉", "白沙鄉", "西嶼鄉", "望安鄉", "七美鄉"],
    "金門縣": ["金城鎮", "金湖鎮", "金沙鎮", "金寧鄉", "烈嶼鄉", "烏坵鄉"],
    "連江縣": ["南竿鄉", "北竿鄉", "莒光鄉", "東引鄉"],
}

FAMILY_API_URL = "https://api.map.com.tw/net/familyShop.aspx"
FAMILY_API_KEY = "6F30E8BF706D653965BDE302661D1241F8BE9EBC"
IBOX_OPENDATA_API = "https://data.gov.tw/api/v2/rest/dataset/52779"
IBOX_POST_PAGE_URL = "https://www.post.gov.tw/post/internet/Postal/index.jsp?ID=1467189235792"


def http_get_text(url, headers=None, timeout=25):
    """通用 HTTP GET 請求，自動嘗試 UTF-8 / Big5 解碼。"""
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=timeout) as resp:
        raw = resp.read()
    for enc in ("utf-8-sig", "utf-8", "cp950", "big5"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def normalize_city(text):
    """統一將「臺」轉為「台」，對齊 index.html 的 TW_DISTRICTS 鍵名。"""
    return (text or "").strip().replace("臺", "台")


def match_city_dist_from_addr(addr):
    """從完整地址反推所屬縣市與鄉鎮市區。"""
    norm = normalize_city(addr)
    for city, dists in TW_DISTRICTS.items():
        if city in norm:
            # 依長度由長到短比對，避免子字串誤判
            for dist in sorted(dists, key=len, reverse=True):
                dist_norm = normalize_city(dist)
                if dist in addr or dist_norm in norm:
                    return city, dist
    return None, None


def fetch_familymart_district(city, dist):
    """抓取指定縣市與鄉鎮市區的全家便利商店清單。"""
    city_candidates = [city]
    if "台" in city:
        city_candidates.append(city.replace("台", "臺"))

    for c_name in city_candidates:
        params = urllib.parse.urlencode({
            "searchType": "ShopList",
            "type": "",
            "city": c_name,
            "area": dist,
            "road": "",
            "fun": "showStoreList",
            "key": FAMILY_API_KEY,
        })
        url = f"{FAMILY_API_URL}?{params}"
        try:
            body = http_get_text(url, headers={"Referer": "https://www.family.com.tw/"})
            start = body.find("[")
            end = body.rfind("]")
            if start == -1 or end == -1 or end <= start:
                continue
            rows = json.loads(body[start : end + 1])
            if not isinstance(rows, list) or len(rows) == 0:
                continue

            results = []
            for r in rows:
                name = str(r.get("NAME") or "").strip()
                addr = str(r.get("addr") or "").strip()
                code = str(r.get("pkey") or r.get("SERID") or "").strip()
                if not name:
                    continue
                label = f"{name}（{code}）｜{addr}" if code else f"{name}｜{addr}"
                results.append(label)
            if results:
                return sorted(set(results))
        except Exception as exc:
            print(f"[FamilyMart] {c_name}{dist} 抓取失敗: {exc}")
    return []


def fetch_all_familymart():
    """遍歷全台 22 縣市、368 鄉鎮市區抓取全家門市。"""
    data = {}
    total_count = 0
    for city, dists in TW_DISTRICTS.items():
        city_map = {}
        for dist in dists:
            stores = fetch_familymart_district(city, dist)
            if stores:
                city_map[dist] = stores
                total_count += len(stores)
            time.sleep(0.08)  # 溫和節流，避免觸發限流
        if city_map:
            data[city] = city_map
        print(f"[FamilyMart] 完成 {city}（累計 {total_count} 間）")
    return data, total_count


def parse_ibox_csv(csv_text):
    """解析政府資料開放平臺 i郵箱 CSV。"""
    import csv
    import io

    data = {}
    count = 0
    reader = csv.DictReader(io.StringIO(csv_text))
    for row in reader:
        name = (row.get("名稱") or row.get("站點名稱") or row.get("ADMName") or "").strip()
        addr = (row.get("地址") or row.get("ADMAddress") or "").strip()
        if not name or not addr:
            continue
        city, dist = match_city_dist_from_addr(addr)
        if not city or not dist:
            continue
        data.setdefault(city, {}).setdefault(dist, []).append(f"{name}｜{addr}")
        count += 1
    return data, count


def parse_ibox_html_table(html_text):
    """備援方案：解析中華郵政官網 i郵箱據點清單 HTML 表格。"""
    from html.parser import HTMLParser

    class TableParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_td = False
            self.cur_row = []
            self.cur_cell = []
            self.rows = []

        def handle_starttag(self, tag, attrs):
            if tag == "tr":
                self.cur_row = []
            elif tag == "td":
                self.in_td = True
                self.cur_cell = []

        def handle_endtag(self, tag):
            if tag == "td" and self.in_td:
                self.in_td = False
                self.cur_row.append("".join(self.cur_cell).strip())
            elif tag == "tr" and self.cur_row:
                self.rows.append(self.cur_row)

        def handle_data(self, content):
            if self.in_td:
                self.cur_cell.append(content)

    parser = TableParser()
    parser.feed(html_text)

    data = {}
    count = 0
    for row in parser.rows:
        if len(row) < 3:
            continue
        name = re.sub(r"\s+", "", row[0])
        addr = re.sub(r"\s+", "", row[2])
        if "郵箱" not in name:
            continue
        city, dist = match_city_dist_from_addr(addr)
        if not city or not dist:
            continue
        data.setdefault(city, {}).setdefault(dist, []).append(f"{name}｜{addr}")
        count += 1
    return data, count


def fetch_all_ibox():
    """抓取全台中華郵政 i郵箱據點（優先開放資料集，失敗則自動切換官網清單）。"""
    # 1. 優先透過政府資料開放平臺 API 取得最新 CSV 下載連結
    try:
        meta = json.loads(http_get_text(IBOX_OPENDATA_API))
        resources = (meta.get("result") or {}).get("distribution") or []
        for res in resources:
            fmt = str(res.get("resourceFormat") or "").upper()
            dl_url = res.get("resourceDownloadUrl") or ""
            if fmt == "CSV" and dl_url:
                print(f"[iBox] 從開放資料集下載 CSV: {dl_url}")
                csv_text = http_get_text(dl_url)
                data, count = parse_ibox_csv(csv_text)
                if count > 100:
                    return dedup_store_map(data), count
    except Exception as exc:
        print(f"[iBox] 開放資料集 API 抓取失敗，改用備援官網清單: {exc}")

    # 2. 備援：直接解析中華郵政官網 i郵箱據點清單
    try:
        html_text = http_get_text(IBOX_POST_PAGE_URL)
        data, count = parse_ibox_html_table(html_text)
        if count > 100:
            return dedup_store_map(data), count
    except Exception as exc:
        print(f"[iBox] 官網清單抓取失敗: {exc}")

    return {}, 0


def dedup_store_map(store_map):
    """對每個鄉鎮市區的站點列表去重與排序。"""
    cleaned = {}
    for city, dist_map in store_map.items():
        cleaned[city] = {
            dist: sorted(set(items))
            for dist, items in dist_map.items()
            if items
        }
    return cleaned


def main():
    print("=== 開始抓取全台全家便利商店門市 ===")
    fm_data, fm_count = fetch_all_familymart()
    if fm_count > 0:
        with open("familymart.json", "w", encoding="utf-8") as f:
            json.dump(fm_data, f, ensure_ascii=False, separators=(",", ":"))
        print(f"✅ 已寫入 familymart.json（共 {fm_count} 間門市）")
    else:
        print("⚠️ 未抓取到全家門市資料，保留現有檔案。")

    print("=== 開始抓取全台中華郵政 i郵箱據點 ===")
    ibox_data, ibox_count = fetch_all_ibox()
    if ibox_count > 0:
        with open("ibox.json", "w", encoding="utf-8") as f:
            json.dump(ibox_data, f, ensure_ascii=False, separators=(",", ":"))
        print(f"✅ 已寫入 ibox.json（共 {ibox_count} 座 i郵箱）")
    else:
        print("⚠️ 未抓取到 i郵箱資料，保留現有檔案。")


if __name__ == "__main__":
    main()
