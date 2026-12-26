"""Write a one-track Standard MIDI File: one quarter note per entry, None is a rest."""
import struct
def vlq(n):
 b=[n&127]
 while n>127:n>>=7;b.append(128|n&127)
 return bytes(b[::-1])
def write_midi(path,notes,bpm=120,velocity=100,program=0):
 T=480;e=vlq(0)+b'\xff\x51\x03'+int(60e6/bpm).to_bytes(3,'big')+vlq(0)+bytes([0xC0,program])
 wait=0
 for n in notes:
  if n is None:wait+=T;continue
  e+=vlq(wait)+bytes([0x90,n,velocity])+vlq(T)+bytes([0x80,n,0]);wait=0
 e+=vlq(wait)+b'\xff\x2f\x00'
 with open(path,'wb') as f:f.write(b'MThd'+struct.pack('>IHHH',6,0,1,T)+b'MTrk'+struct.pack('>I',len(e))+e)
 return len(notes)*60/bpm
