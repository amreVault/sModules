# meta developer: @smodules
# meta name: sQuietCommands

import asyncio

from herokutl.types import Message

from .. import loader, utils


@loader.tds
class sQuietCommandsMod(loader.Module):
    """Выполняет любую команду тихо, удаляя за собой сообщение"""

    strings = {
        "name": "sQuietCommands",
        "no_args": (
            "<emoji document_id=5985346521103604145>🚫</emoji> <b>Укажи команду</b>\n"
            "<emoji document_id=6005570495603282482>▪️</emoji> <code>.s &lt;команда&gt;</code>"
        ),
        "not_found": "<emoji document_id=5985346521103604145>🚫</emoji> <b>Команда не найдена</b>",
        "error": (
            "<emoji document_id=5985346521103604145>🚫</emoji> <b>Ошибка при тихом выполнении</b>\n"
            "<emoji document_id=6005570495603282482>▪️</emoji> <code>{}</code>"
        ),
    }

    strings_ru = strings

    async def client_ready(self, client, db):
        self._client = client
        lm = self.lookup("loader") or self.lookup("Loader")
        self._allmodules = getattr(lm, "allmodules", None)

    @staticmethod
    def _rewrite(message: Message, command: str, tail: str):
        """Заменяет текст на `команда аргументы`, сохраняя форматирование аргументов"""

        def utf16_len(text: str) -> int:
            return len(text.encode("utf-16-le")) // 2

        old = message.raw_text.rstrip()
        new = f"{command} {tail}" if tail else command
        old_start = utf16_len(old) - utf16_len(tail)
        shift = utf16_len(new) - utf16_len(old)
        entities = [e for e in (message.entities or []) if tail and e.offset >= old_start]
        for entity in entities:
            entity.offset += shift

        message.raw_text = new
        message.entities = entities

    @loader.command(ru_doc="<команда> - выполнить любую команду тихо, удалив сообщение после выполнения команды")
    async def s(self, message: Message):
        """<command> - run any command silently, deleting the message after execution"""
        args = utils.get_args_raw(message)
        if not args:
            await utils.answer(message, self.strings["no_args"])
            return

        prefix = self._allmodules.get_prefix()
        parts = args.removeprefix(prefix).split(maxsplit=1)
        if not parts:
            await utils.answer(message, self.strings["no_args"])
            return

        cmd, func = self._allmodules.dispatch(parts[0])
        if not func:
            await utils.answer(message, self.strings["not_found"])
            return

        self._rewrite(message, f"{prefix}{cmd}", parts[1] if len(parts) > 1 else "")

        try:
            await func(message)
        except Exception as e:
            await utils.answer(message, self.strings["error"].format(str(e)))
            await asyncio.sleep(4)

        try:
            await message.delete()
        except Exception:
            pass
