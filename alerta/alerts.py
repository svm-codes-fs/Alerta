"""Escalating alarm sound (feature 1) and emergency notifications by Telegram and email (feature 11)."""
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage

import requests

# share of the master volume used at each alarm level
LEVEL_VOLUME = {1: 0.3, 2: 0.65, 3: 1.0}


class AlarmPlayer:
    """Loops alarm.wav and turns it up as the alarm level rises; silent at level 0."""

    def __init__(self, cfg, wav_path):
        self.cfg = cfg
        self.channel = None
        try:
            from pygame import mixer
            mixer.init()
            self.sound = mixer.Sound(wav_path)
        except Exception as e:  # no audio device: keep running without sound
            print('Alarm sound disabled:', e)
            self.sound = None

    def update(self, level):
        if self.sound is None:
            return
        volume = 0 if self.cfg['muted'] else self.cfg['volume'] * LEVEL_VOLUME.get(level, 0)
        if volume <= 0:
            if self.channel is not None:
                self.channel.stop()
                self.channel = None
            return
        if self.channel is None or not self.channel.get_busy():
            self.channel = self.sound.play(loops=-1)
        if self.channel is not None:
            self.channel.set_volume(volume)


class TelegramNotifier:
    """Sends an emergency message with a snapshot through a Telegram bot.

    Set up once: create a bot with @BotFather (gives the bot token), send your bot any
    message, then open https://api.telegram.org/bot<TOKEN>/getUpdates to read your chat id.
    Enter both on the dashboard; they are stored only in the local config.json.
    """

    COOLDOWN = 300  # seconds between two automatic emergency messages

    def __init__(self, cfg):
        self.cfg = cfg
        self.last_sent = None
        self.last_error = ''
        self.sending = False

    @property
    def configured(self):
        return bool(self.cfg['telegram_bot_token'] and self.cfg['telegram_chat_id'])

    def ready(self):
        return (self.cfg['telegram_enabled'] and self.configured and not self.sending
                and (self.last_sent is None or time.time() - self.last_sent > self.COOLDOWN))

    def send(self, text, jpeg=None):
        if not self.configured:
            self.last_error = 'Bot token and chat id are not set'
            return False
        self.sending = True
        threading.Thread(target=self._send, args=(text, jpeg), daemon=True).start()
        return True

    def _send(self, text, jpeg):
        url = f"https://api.telegram.org/bot{self.cfg['telegram_bot_token']}/"
        try:
            if jpeg:
                r = requests.post(url + 'sendPhoto', data={'chat_id': self.cfg['telegram_chat_id'], 'caption': text},
                                  files={'photo': ('snapshot.jpg', jpeg, 'image/jpeg')}, timeout=15)
            else:
                r = requests.post(url + 'sendMessage', data={'chat_id': self.cfg['telegram_chat_id'], 'text': text},
                                  timeout=15)
            body = r.json()
            if body.get('ok'):
                self.last_sent, self.last_error = time.time(), ''
            else:
                self.last_error = body.get('description', f'HTTP {r.status_code}')
        except Exception as e:
            # never echo the request URL: it contains the bot token
            self.last_error = type(e).__name__
        finally:
            self.sending = False


class EmailNotifier:
    """Sends an emergency email with the snapshot attached, through Gmail's SMTP server.

    Set up once: turn on 2-Step Verification for the sending Google account, then create an
    App Password at https://myaccount.google.com/apppasswords. Enter the Gmail address, the
    16-character App Password and the recipients on the dashboard (stored only in config.json).
    """

    HOST, PORT = 'smtp.gmail.com', 465

    def __init__(self, cfg):
        self.cfg = cfg
        self.last_sent = None
        self.last_error = ''
        self.sending = False

    def recipients(self):
        return [a.strip() for a in self.cfg['email_to'].replace(';', ',').split(',') if a.strip()]

    @property
    def configured(self):
        return bool(self.cfg['email_address'] and self.cfg['email_app_password'] and self.recipients())

    def send(self, text, jpeg=None):
        if not self.configured:
            self.last_error = 'Gmail address, App Password and recipient are not set'
            return False
        self.sending = True
        threading.Thread(target=self._send, args=(text, jpeg), daemon=True).start()
        return True

    def _send(self, text, jpeg):
        msg = EmailMessage()
        msg['Subject'] = text.split(' (')[0].strip()[:90]  # e.g. "Alerta SOS: the driver pressed the SOS button."
        msg['From'] = self.cfg['email_address']
        msg['To'] = ', '.join(self.recipients())
        msg.set_content(text + '\n\nSent automatically by the Alerta driver drowsiness monitor.')
        if jpeg:
            msg.add_attachment(jpeg, maintype='image', subtype='jpeg', filename='snapshot.jpg')
        try:
            with smtplib.SMTP_SSL(self.HOST, self.PORT, context=ssl.create_default_context(), timeout=20) as smtp:
                smtp.login(self.cfg['email_address'], self.cfg['email_app_password'].replace(' ', ''))
                smtp.send_message(msg)
            self.last_sent, self.last_error = time.time(), ''
        except smtplib.SMTPAuthenticationError:
            self.last_error = 'Gmail rejected the login: check the address and App Password'
        except Exception as e:
            self.last_error = f'{type(e).__name__}: {e}'[:200]
        finally:
            self.sending = False


class Notifiers:
    """Sends each emergency message through every channel that is set up (Telegram and/or email)."""

    COOLDOWN = 300  # seconds between two automatic emergency messages

    def __init__(self, cfg):
        self.cfg = cfg
        self.telegram = TelegramNotifier(cfg)
        self.email = EmailNotifier(cfg)
        self.channels = {'Telegram': self.telegram, 'Email': self.email}

    @property
    def configured(self):
        return any(c.configured for c in self.channels.values())

    @property
    def sending(self):
        return any(c.sending for c in self.channels.values())

    @property
    def last_sent(self):
        return max((c.last_sent for c in self.channels.values() if c.last_sent), default=None)

    @property
    def last_error(self):
        errors = '; '.join(f'{n}: {c.last_error}' for n, c in self.channels.items()
                           if c.configured and c.last_error)
        return errors or ('' if self.configured else 'No Telegram bot or email is set up')

    def ready(self):
        return (self.cfg['telegram_enabled'] and self.configured and not self.sending
                and (self.last_sent is None or time.time() - self.last_sent > self.COOLDOWN))

    def send(self, text, jpeg=None):
        """Starts sending on every configured channel; returns their names (empty if none is set up)."""
        return [n for n, c in self.channels.items() if c.configured and c.send(text, jpeg)]
