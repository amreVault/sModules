# meta developer: @smodules
# meta name: sRespondent

import re

from herokutl.types import Message

from .. import loader, utils


@loader.tds
class sRespondentMod(loader.Module):
    """Автоответчик по триггерам"""

    strings = {
        "name": "sRespondent",
        "no_args": (
            "<emoji document_id=5985346521103604145>🚫</emoji> <b>Укажи ключевую фразу и ответ через</b> <code>;</code>\n"
            "<emoji document_id=5879841310902324730>▪️</emoji> <code>.sradd &lt;ключевая фраза&gt;; &lt;ответ&gt;</code>"
        ),
        "added": "<emoji document_id=5985596818912712352>✅</emoji> <b>Автоответ на</b> <code>{}</code> <b>сохранён</b>",
        "no_key": "<emoji document_id=5985346521103604145>🚫</emoji> <b>Укажи ключевое слово</b>",
        "not_found": "<emoji document_id=5985346521103604145>🚫</emoji> <b>Такого ключа нет</b>",
        "removed": "<emoji document_id=5879896690210639947>🗑</emoji> <b>Автоответ на</b> <code>{}</code> <b>удалён</b>",
        "empty_list": "<emoji document_id=5985346521103604145>🚫</emoji> <b>Список пуст</b>",
        "list_header": "<emoji document_id=5877260593903177342>⚙️</emoji> <b>Автоответы:</b>\n\n",
        "list_item": "<emoji document_id=5879841310902324730>▪️</emoji> <code>{}</code> — {}\n",
        "on": "<emoji document_id=5985596818912712352>✅</emoji> <b>Автоответчик включён</b>",
        "off": "<emoji document_id=5879896690210639947>🗑</emoji> <b>Автоответчик выключен</b>",
    }

    strings_ru = strings

    def __init__(self):
        self._db_key = "sRespondent.keywords"
        self._state_key = "sRespondent.enabled"

    async def client_ready(self, client, db):
        self._client = client
        self._db = db
        self._keywords = self._migrate(self._db_key, "sAutoReply.keywords", {})
        self._enabled = self._migrate(self._state_key, "sAutoReply.enabled", False)

    def _migrate(self, key, old_key, default):
        value = self._db.get(self.strings["name"], key, None)
        if value is None:
            value = self._db.get("sAutoReply", old_key, default)
            self._db.set(self.strings["name"], key, value)
        return value

    def _save(self):
        self._db.set(self.strings["name"], self._db_key, self._keywords)

    @loader.command(ru_doc="включить/выключить автоответчик")
    async def srtoggle(self, message: Message):
        """toggle the auto reply on/off"""
        self._enabled = not self._enabled
        self._db.set(self.strings["name"], self._state_key, self._enabled)
        await utils.answer(message, self.strings["on"] if self._enabled else self.strings["off"])

    @loader.command(ru_doc="<ключевая фраза>; <ответ> - добавить автоответ")
    async def sradd(self, message: Message):
        """<key phrase>; <reply> - add an auto reply"""
        args = utils.get_args_raw(message)
        if not args or ";" not in args:
            await utils.answer(message, self.strings["no_args"])
            return

        key, reply = args.split(";", maxsplit=1)
        key = key.strip().lower()
        reply = reply.strip()

        if not key or not reply:
            await utils.answer(message, self.strings["no_args"])
            return

        self._keywords[key] = reply
        self._save()

        await utils.answer(message, self.strings["added"].format(key))

    @loader.command(ru_doc="<ключевая фраза> - удалить автоответ")
    async def srdel(self, message: Message):
        """<key phrase> - remove an auto reply"""
        args = utils.get_args_raw(message)
        if not args:
            await utils.answer(message, self.strings["no_key"])
            return

        key = args.strip().lower()
        if key not in self._keywords:
            await utils.answer(message, self.strings["not_found"])
            return

        del self._keywords[key]
        self._save()
        await utils.answer(message, self.strings["removed"].format(key))

    @loader.command(ru_doc="список автоответов")
    async def srlist(self, message: Message):
        """list of auto replies"""
        if not self._keywords:
            await utils.answer(message, self.strings["empty_list"])
            return

        text = self.strings["list_header"]
        for key, reply in self._keywords.items():
            text += self.strings["list_item"].format(key, reply)

        await utils.answer(message, text)

    @loader.watcher()
    async def watcher(self, message: Message):
        if not isinstance(message, Message):
            return
        if not self._enabled or message.out:
            return
        if not (message.is_private or message.mentioned):
            return
        if not message.text or not self._keywords:
            return

        text_lower = message.text.lower()
        for key, reply in self._keywords.items():
            if re.search(rf"\b{re.escape(key)}\b", text_lower):
                try:
                    await message.reply(reply)
                except Exception:
                    pass
                return
