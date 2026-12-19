import time
import serial

class GSM:
    def __init__(self, cfg):
        self.port = serial.Serial(cfg['serial_port'], cfg['baud'], timeout=0.2)
    def wait(self, expected, timeout=5):
        data = b''
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            data += self.port.read(256)
            if b'ERROR' in data: raise RuntimeError(data.decode(errors='replace'))
            if expected in data: return data.decode(errors='replace')
        raise RuntimeError('Modem timeout: '+data.decode(errors='replace'))
    def cmd(self, command):
        self.port.reset_input_buffer()
        self.port.write((command+'\r').encode('ascii'))
        return self.wait(b'OK')
    def status(self):
        return '\n'.join(self.cmd(c) for c in ['AT','AT+CPIN?','AT+CSQ','AT+CREG?'])
    def send(self, phone, message):
        if not phone.startswith('+') or not phone[1:].isdigit(): raise ValueError('Use international phone number')
        self.cmd('AT'); self.cmd('AT+CMGF=1')
        self.port.reset_input_buffer()
        self.port.write(('AT+CMGS="'+phone+'"\r').encode('ascii'))
        self.wait(b'>')
        self.port.write(message[:150].encode('ascii',errors='replace')+b'\x1a')
        result=self.wait(b'OK',60)
        if '+CMGS:' not in result: raise RuntimeError('No SMS submission confirmation')
        return result
    def call(self, phone):
        if not phone.startswith('+') or not phone[1:].isdigit(): raise ValueError('Use international contact number')
        self.cmd('AT')
        try:
            self.cmd('ATD'+phone+';')
            time.sleep(15)
        finally:
            self.cmd('ATH')
    def close(self): self.port.close()
