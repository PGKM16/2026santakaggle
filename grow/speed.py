"""Speed check between machines: 60 s of the P1 cooling on 0849, additions per second.   python3 grow/speed.py"""
import plain as p
P, A = p.all_starts(); x = p.cool(P['scored_0849'], A['scored_0849'], 1, 60); print('start', x['start'], 'set', x['set'], 'adds per s', round(x['add'] / 60))
