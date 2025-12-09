import json, time, urllib.request
from datetime import datetime

class Bot:
    def __init__(self, token):
        self.token = token
        self.url = "https://api.telegram.org/bot" + token + "/"
        self.users = {}
        self.nums = {}
    
    def req(self, method, data=None):
        try:
            url = self.url + method
            if data:
                data_bytes = json.dumps(data).encode('utf-8')
                req = urllib.request.Request(url, data=data_bytes)
                req.add_header('Content-Type', 'application/json')
            else:
                req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except:
            return None
    
    def send(self, cid, text, btns=None):
        data = {"chat_id": cid, "text": text, "parse_mode": "HTML"}
        if btns: data["reply_markup"] = {"inline_keyboard": btns}
        return self.req("sendMessage", data)
    
    def ans(self, cb_id, txt=""):
        return self.req("answerCallbackQuery", {"callback_query_id": cb_id, "text": txt})
    
    def updates(self, offset=None):
        url = self.url + "getUpdates"
        if offset: url += f"?offset={offset}&timeout=30"
        else: url += "?timeout=30"
        try:
            with urllib.request.urlopen(url, timeout=35) as r:
                return json.loads(r.read().decode('utf-8'))
        except:
            return {"ok": False, "result": []}
    
    def get_time(self):
        """Текущее локальное время"""
        return datetime.now().strftime('%H:%M')
    
    def start_btns(self):
        return [
            [{"text": "📱 Сдать номер", "callback_data": "seller"}],
            [{"text": "👤 Стать покупателем", "callback_data": "buyer_code"}]
        ]
    
    def buyer_btns(self):
        return [
            [{"text": "📋 Свободные", "callback_data": "free"}],
            [{"text": "🔍 Найти", "callback_data": "find"}],
            [{"text": "📦 Заказы", "callback_data": "orders"}],
            [{"text": "✅ Успешные", "callback_data": "success"}]
        ]
    
    def seller_btns(self):
        return [
            [{"text": "➕ Добавить", "callback_data": "add"}],
            [{"text": "📊 Мои", "callback_data": "my"}]
        ]
    
    def status_btns(self):
        """Кнопки с текущим временем"""
        now = self.get_time()
        return [
            [{"text": f"✅ Встал ({now})", "callback_data": "ok"}],
            [{"text": f"❌ Не встал ({now})", "callback_data": "fail"}]
        ]
    
    def msg(self, m):
        cid = m["chat"]["id"]
        txt = m.get("text", "").strip()
        
        if txt == "/start":
            self.send(cid, "👋 <b>MAX БОТ</b>\nВыберите:", self.start_btns())
            self.users[cid] = {"role": "", "state": ""}
            return
        
        u = self.users.get(cid, {})
        r = u.get("role")
        s = u.get("state")
        
        if s == "code":
            if txt.lower() == "lolpop":
                self.users[cid] = {"role": "buyer", "state": "menu"}
                self.send(cid, "✅ <b>Покупатель!</b>", self.buyer_btns())
            else:
                self.send(cid, "❌ Неверный код")
            return
        
        if r == "seller" and s == "add":
            self.add_num(cid, txt)
        elif r == "seller" and s == "wait":
            self.send_code(cid, txt)
        elif r == "buyer" and s == "find":
            self.find_num(cid, txt)
        elif r == "buyer" and s == "ask":
            self.status(cid, txt)
    
    def cb(self, c):
        cid = c["message"]["chat"]["id"]
        data = c["data"]
        cb_id = c["id"]
        
        if data == "seller":
            self.users[cid] = {"role": "seller", "state": "menu"}
            self.ans(cb_id, "Сдатчик")
            self.send(cid, "📱 <b>Сдатчик</b>", self.seller_btns())
        
        elif data == "buyer_code":
            self.users[cid]["state"] = "code"
            self.ans(cb_id, "Введите ")
            self.send(cid, "👤 Код: <code></code>")
        
        elif data == "free":
            free = []
            for p, i in self.nums.items():
                if i.get("st") == "free":
                    t = i.get("t", "")
                    free.append(f"📱 <code>{p}</code> ({t})")
            if free:
                self.ans(cb_id, f"Свободных: {len(free)}")
                show = free[:5]
                self.send(cid, "📋 <b>Свободные:</b>\n\n" + "\n".join(show))
                btns = []
                for p in show:
                    ph = p.split(" ")[1].replace("<code>", "").replace("</code>", "").split("(")[0].strip()
                    btns.append([{"text": f"Выбрать {ph}", "callback_data": f"pick_{ph}"}])
                if btns:
                    self.send(cid, "👇 Выберите:", btns)
            else:
                self.ans(cb_id, "Нет")
                self.send(cid, "📭 Нет номеров")
        
        elif data == "find":
            self.users[cid]["state"] = "find"
            self.ans(cb_id, "Введите номер")
            self.send(cid, "🔍 Номер (формат: +79991234567):")
        
        elif data == "orders":
            orders = []
            for p, i in self.nums.items():
                if i.get("buyer") == cid:
                    st = i.get("st", "")
                    t = i.get("t", "")
                    if st == "busy": orders.append(f"📱 {p} - ⏳ ({t})")
                    elif st == "wait": orders.append(f"📱 {p} - 📨 ({t})")
                    elif st == "ok": 
                        ok_t = i.get("ok_t", t)
                        orders.append(f"📱 {p} - ✅ ({ok_t})")
                    elif st == "fail": 
                        fail_t = i.get("fail_t", t)
                        orders.append(f"📱 {p} - ❌ ({fail_t})")
                    elif st == "crash": orders.append(f"📱 {p} - 💥 ({i.get('crash_t', t)})")
            if orders:
                self.ans(cb_id, f"Заказов: {len(orders)}")
                self.send(cid, "📦 <b>Заказы:</b>\n\n" + "\n".join(orders))
            else:
                self.ans(cb_id, "Нет")
                self.send(cid, "📭 Нет заказов")
        
        elif data == "success":
            success = []
            for p, i in self.nums.items():
                if i.get("buyer") == cid and i.get("st") == "ok":
                    ok_t = i.get("ok_t", "")
                    success.append(f"📱 <code>{p}</code> (встал: {ok_t})")
            if success:
                self.ans(cb_id, f"Успешных: {len(success)}")
                show = success[:5]
                self.send(cid, "✅ <b>Успешные:</b>\n\n" + "\n".join(show))
                btns = []
                for p in show:
                    ph = p.split(" ")[1].replace("<code>", "").replace("</code>", "").split("(")[0].strip()
                    btns.append([{"text": f"💥 {ph} слетел", "callback_data": f"crash_{ph}"}])
                if btns:
                    self.send(cid, "👇 Слетели:", btns)
            else:
                self.ans(cb_id, "Нет")
                self.send(cid, "✅ Нет успешных")
        
        elif data == "add":
            self.users[cid]["state"] = "add"
            self.ans(cb_id, "Введите номер")
            self.send(cid, "➕ Номер для сдачи:")
        
        elif data == "my":
            nums = []
            for p, i in self.nums.items():
                if i.get("seller") == cid:
                    st = i.get("st", "free")
                    t = i.get("t", "")
                    if st == "free": nums.append(f"📱 {p} - 🟢 ({t})")
                    elif st == "busy": nums.append(f"📱 {p} - 🟡 ({t})")
                    elif st == "wait": nums.append(f"📱 {p} - 📨 ({t})")
                    elif st == "ok": nums.append(f"📱 {p} - ✅ ({i.get('ok_t', t)})")
                    elif st == "fail": nums.append(f"📱 {p} - ❌ ({i.get('fail_t', t)})")
                    elif st == "crash": nums.append(f"📱 {p} - 💥 ({i.get('crash_t', t)})")
            if nums:
                self.ans(cb_id, f"Номеров: {len(nums)}")
                self.send(cid, "📊 <b>Номера:</b>\n\n" + "\n".join(nums))
            else:
                self.ans(cb_id, "Нет")
                self.send(cid, "📭 Нет номеров")
        
        elif data.startswith("pick_"):
            ph = data.replace("pick_", "")
            if ph in self.nums and self.nums[ph]["st"] == "free":
                self.order(cid, ph)
            else:
                self.ans(cb_id, "❌ Занят")
                self.send(cid, "❌ Занят")
        
        elif data == "ok":
            ph = self.users[cid].get("phone")
            if not ph:
                for p, i in self.nums.items():
                    if i.get("buyer") == cid and i.get("st") == "wait":
                        ph = p
                        break
            
            if ph:
                now = self.get_time()
                self.nums[ph]["st"] = "ok"
                self.nums[ph]["ok_t"] = now
                self.nums[ph]["t"] = now
                seller = self.nums[ph].get("seller")
                if seller:
                    self.send(seller, f"🎉 <b>ВСТАЛ!</b>\n\n📱 {ph}\n🕒 {now}")
                self.send(cid, f"✅ <b>Спасибо!</b>\n\n📱 {ph}\n✅ Встал в {now}", self.buyer_btns())
                if "phone" in self.users[cid]:
                    self.users[cid]["phone"] = None
                self.users[cid]["state"] = "menu"
        
        elif data == "fail":
            ph = self.users[cid].get("phone")
            if not ph:
                for p, i in self.nums.items():
                    if i.get("buyer") == cid and i.get("st") == "wait":
                        ph = p
                        break
            
            if ph:
                now = self.get_time()
                self.nums[ph]["st"] = "fail"
                self.nums[ph]["fail_t"] = now
                self.nums[ph]["t"] = now
                seller = self.nums[ph].get("seller")
                if seller:
                    self.send(seller, f"❌ <b>НЕ ВСТАЛ</b>\n\n📱 {ph}\n🕒 {now}")
                self.send(cid, f"❌ <b>Спасибо!</b>\n\n📱 {ph}\n❌ Не встал в {now}", self.buyer_btns())
                if "phone" in self.users[cid]:
                    self.users[cid]["phone"] = None
                self.users[cid]["state"] = "menu"
        
        elif data.startswith("crash_"):
            ph = data.replace("crash_", "")
            if ph in self.nums and self.nums[ph].get("buyer") == cid:
                if self.nums[ph]["st"] == "ok":
                    now = self.get_time()
                    self.nums[ph]["st"] = "crash"
                    self.nums[ph]["crash_t"] = now
                    self.nums[ph]["t"] = now
                    seller = self.nums[ph].get("seller")
                    if seller:
                        self.send(seller, f"💥 <b>СЛЕТЕЛ!</b>\n\n📱 {ph}\n🕒 {now}")
                    self.send(cid, f"💥 <b>Отмечено!</b>\n\n📱 {ph}\n💥 Слетел в {now}", self.buyer_btns())
                    self.ans(cb_id, "Слетел")
    
    def fix_phone(self, p):
        p = p.strip()
        if p.startswith('+7') and len(p)==12 and p[1:].isdigit():
            return p
        elif p.startswith('8') and len(p)==11 and p.isdigit():
            return '+7' + p[1:]
        elif p.startswith('7') and len(p)==11 and p.isdigit():
            return '+' + p
        return None
    
    def add_num(self, cid, txt):
        p = self.fix_phone(txt)
        if not p:
            self.send(cid, "❌ Неверно")
            return
        now = self.get_time()
        self.nums[p] = {"seller": cid, "st": "free", "t": now}
        self.users[cid]["state"] = "menu"
        self.send(cid, f"✅ <code>{p}</code> добавлен!\n🕒 {now}", self.seller_btns())
    
    def order(self, buyer, phone):
        seller = self.nums[phone]["seller"]
        now = self.get_time()
        self.nums[phone]["st"] = "busy"
        self.nums[phone]["t"] = now
        self.nums[phone]["buyer"] = buyer
        self.send(buyer, f"✅ Заказан номер <code>{phone}</code>\n⏳ Ждите код...\n🕒 {now}", self.buyer_btns())
        self.send(seller, f"🎉 <b>НОВЫЙ ЗАКАЗ!</b>\n\n📱 {phone}\n🕒 {now}\n👤 Покупатель ждет код", self.seller_btns())
        self.users[seller]["state"] = "wait"
        self.users[seller]["phone"] = phone
    
    def find_num(self, buyer, txt):
        p = self.fix_phone(txt)
        if not p:
            self.send(buyer, "❌ Неверно")
            return
        if p in self.nums:
            if self.nums[p]["st"] == "free":
                self.order(buyer, p)
            else:
                self.send(buyer, f"❌ {p} занят")
        else:
            self.send(buyer, f"❌ {p} нет")
        self.users[buyer]["state"] = "menu"
    
    def send_code(self, seller, txt):
        code = txt.strip()
        phone = self.users[seller].get("phone")
        if not phone or phone not in self.nums:
            self.send(seller, "❌ Ошибка")
            self.users[seller]["state"] = "menu"
            return
        buyer = self.nums[phone].get("buyer")
        if not buyer:
            self.send(seller, "❌ Нет покупателя")
            self.users[seller]["state"] = "menu"
            return
        now = self.get_time()
        self.send(buyer, f"🎉 <b>SMS-КОД ПОЛУЧЕН!</b>\n\n📱 {phone}\n🔢 <b>{code}</b>\n🕒 {now}", self.status_btns())
        self.users[buyer]["phone"] = phone
        self.users[buyer]["state"] = "ask"
        self.send(seller, f"✅ <b>Код отправлен!</b>\n\n📱 {phone}\n🔢 {code}\n🕒 {now}", self.seller_btns())
        self.nums[phone]["st"] = "wait"
        self.nums[phone]["t"] = now
        self.nums[phone]["code"] = code
        self.users[seller]["state"] = "menu"
    
    def status(self, buyer, txt):
        phone = self.users[buyer].get("phone")
        if not phone:
            for p, i in self.nums.items():
                if i.get("buyer") == buyer and i.get("st") == "wait":
                    phone = p
                    break
        if not phone:
            self.send(buyer, "❌ Ошибка")
            self.users[buyer]["state"] = "menu"
            return
        txt_lower = txt.lower()
        now = self.get_time()
        if "встал" in txt_lower and "не встал" not in txt_lower:
            self.nums[phone]["st"] = "ok"
            self.nums[phone]["ok_t"] = now
            self.nums[phone]["t"] = now
            seller = self.nums[phone].get("seller")
            if seller:
                self.send(seller, f"🎉 <b>НОМЕР ВСТАЛ!</b>\n\n📱 {phone}\n🕒 {now}")
            self.send(buyer, f"✅ <b>Спасибо!</b>\n\n📱 {phone}\n✅ Встал в {now}", self.buyer_btns())
        elif "не встал" in txt_lower:
            self.nums[phone]["st"] = "fail"
            self.nums[phone]["fail_t"] = now
            self.nums[phone]["t"] = now
            seller = self.nums[phone].get("seller")
            if seller:
                self.send(seller, f"❌ <b>НЕ ВСТАЛ</b>\n\n📱 {phone}\n🕒 {now}")
            self.send(buyer, f"❌ <b>Спасибо!</b>\n\n📱 {phone}\n❌ Не встал в {now}", self.buyer_btns())
        else:
            self.send(buyer, "❓ Нажмите кнопку:", self.status_btns())
            return
        if "phone" in self.users[buyer]:
            self.users[buyer]["phone"] = None
        self.users[buyer]["state"] = "menu"
    
    def run(self):
        print(f"🤖 Бот запущен {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        last = 0
        while True:
            try:
                up = self.updates(last)
                if up.get("ok"):
                    for u in up["result"]:
                        last = u["update_id"] + 1
                        if "callback_query" in u:
                            self.cb(u["callback_query"])
                        elif "message" in u:
                            self.msg(u["message"])
                time.sleep(0.1)
            except KeyboardInterrupt:
                print("\n🛑 Стоп")
                break
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(5)

if __name__ == "__main__":
    TOKEN = "8489865823:AAFv2yJWKtCiw4iK6F__-W9nS8_Ex0BfY1g"
    if TOKEN == "ВАШ_ТОКЕН":
        TOKEN = input("Токен: ").strip()
    bot = Bot(TOKEN)
    bot.run()