import random
import streamlit as st

st.set_page_config(page_title='10리터를 묻어라', page_icon='🛰️', layout='centered')
st.markdown('''<style>
.stApp {background:#07111e;color:#e2efff;}
[data-testid="stAppViewContainer"] .block-container {max-width:800px;padding-top:4rem;}
.stButton button {background:#102b40;color:#91f6e1;border:1px solid #397987;}
.console {border:1px solid #397987;background:#0d2032;padding:18px;border-radius:8px;color:#91f6e1;font-family:monospace;}
</style>''', unsafe_allow_html=True)

# 교육용 시나리오: 압력값은 실제 상태방정식 계산이 아닌 연출용 데이터(MPa).
# 목표량마다 다른 저장 구역이 배정되므로 압력값은 부피에 단순 비례하지 않는다.
MISSIONS = {10: ('A-07', 10.6), 50: ('B-12', 11.0), 100: ('C-03', 11.4)}
LIMIT = 10.0
MODELS = {
    '이상기체방정식': (-2.1, '분자 간 상호작용과 분자 자체의 부피를 무시한다.'),
    '반데르발스 방정식': (-1.1, '분자의 부피와 인력을 반영하지만 모델 오차가 남을 수 있다.'),
    'Peng–Robinson 방정식': (0.2, '고압 유체의 상태를 추정하는 데 쓰이는 상태방정식이다.'),
    'Span–Wagner 방정식': (0.0, '순수 CO₂의 상태를 기술하는 데 쓰이는 기준 모델이다.'),
    '베르누이 방정식': (None, '유체 흐름의 에너지 관계를 나타내며, CO₂의 상태방정식은 아니다.'),
}
S = st.session_state
S.setdefault('phase', 'intro')


def start_mission():
    # 새 임무를 시작할 때만 목표량을 정한다. 위젯 조작으로 바뀌지 않는다.
    S.liters = random.choice(list(MISSIONS))
    S.day = 0
    S.phase = 'alert'


def accept():
    S.phase = 'plan'


def commit(action):
    # 결과 화면에서 선택한 모델과 주입 전략을 다시 확인할 수 있도록 저장한다.
    S.chosen = S.model_card
    S.action = action
    S.day = 0
    S.phase = 'monitor'


def next_day():
    S.day += 1


if S.phase == 'intro':
    st.caption('CCS OPERATIONS  /  INTERACTIVE MISSION')
    st.title('10리터를 묻어라')
    st.write('포집된 이산화탄소가 도착했다. 방정식을 고르고, 암석층에 안전하게 저장하라.')
    st.button('▶ 시작', on_click=start_mission, type='primary')
    st.stop()

zone, full_pressure = MISSIONS[S.liters]
st.markdown(f'<div class="console">● CCS CONTROL TERMINAL ─ ONLINE<br>STORAGE ZONE: {zone} / OPERATOR: YOU</div>', unsafe_allow_html=True)
st.caption('교육용 가상 시뮬레이션 · 압력값은 실제 계산값이 아닙니다.')

if S.phase == 'alert':
    st.subheader('🔔 신규 주입 의뢰')
    st.info(f'지상 탱크의 순수 CO₂ **{S.liters} L**를 {zone} 구역의 다공성 암석층에 저장하십시오.')
    st.write('**부피 표기 조건:** 지상 탱크 기준 20 °C, 1 bar. 지하에서의 부피가 아닙니다.')
    st.button('의뢰 수락', on_click=accept, type='primary')

elif S.phase == 'plan':
    st.subheader('01 / 방정식 선택 및 주입 계획')
    st.write(f'주입 목표: **{S.liters} L** · 저장 구역의 압력 경보 기준: **{LIMIT:.1f} MPa**')
    model = st.radio('사용할 방정식', list(MODELS), key='model_card')
    offset, note = MODELS[model]
    st.caption(note)
    if offset is None:
        st.warning('모델 오류: 이 식으로는 필요한 CO₂ 상태를 예측할 수 없습니다. 다른 방정식을 선택하세요.')
    else:
        predicted = full_pressure + offset
        st.metric('전량 일괄 주입 시 예상 최대 압력', f'{predicted:.1f} MPa')
        st.write(f'경보 기준까지 예상 여유: **{LIMIT - predicted:+.1f} MPa**')
    st.caption('분할 주입은 1차 주입 후 센서를 확인하고, 압력이 충분히 내려갔을 때만 나머지를 주입합니다.')
    a, b, c = st.columns(3)
    a.button('전량 주입', disabled=offset is None, on_click=commit, args=('full',))
    b.button('분할 주입 + 관측', disabled=offset is None, on_click=commit, args=('split',))
    c.button('주입 보류', on_click=commit, args=('hold',))

elif S.phase == 'monitor':
    # 가상 저장층의 시간 경과를 재현한다. 일괄 주입 때만 이 시나리오에서 경보 기준을 넘는다.
    action = S.action
    peak = {'full': full_pressure, 'split': 9.3, 'hold': 7.8}[action]
    pressures = {'full': [9.1, peak, 9.8], 'split': [8.7, 8.1, peak], 'hold': [7.8] * 3}
    times = ['주입 결정 직후', '1일 후', '30일 후']
    day = S.day
    st.subheader(f'02 / 저장층 관측 · {times[day]}')
    st.progress((day + 1) / 3)
    actual = pressures[action][day]
    st.metric('관측 센서 압력', f'{actual:.1f} MPa')
    # 지하 단면도를 콘솔 로그처럼 표현한다. 균열·누출은 이 임무의 가상 사건이다.
    section = {
        'full': ['덮개암 정상 / 저장층에 CO₂ 유입', '압력 경보 / 가상 균열 경로 감지', '균열 경로를 따라 CO₂ 이동 / 누출 신호 확인'],
        'split': ['덮개암 정상 / 1차 주입 완료', '압력 완화 확인 / 2차 주입 승인', '덮개암 정상 / 2차 주입 완료'],
        'hold': ['밸브 닫힘 / 주입 없음'] * 3,
    }
    st.code(f'지표면 ─────────────────────\n덮개암 · 저장층 관측 로그\n> {section[action][day]}', language=None)
    if actual > LIMIT:
        st.error('🚨 압력 경보! 모델 예측과 별개로, 센서가 운영 기준 초과를 감지했습니다.')
    if day < 2:
        st.button('시간 보내기 →', on_click=next_day, type='primary')
    else:
        if action == 'full':
            st.error('임무 실패 · 누출 감지. 관제실이 비상 대응에 돌입했습니다.')
        elif action == 'split':
            st.success(f'임무 성공 · 목표량 {S.liters} L(지상 기준) 저장. 관측 기간 내 누출 신호 없음.')
        else:
            st.warning('사고 없음 · 하지만 주입을 보류해 저장 목표는 미달성입니다.')
        offset, _ = MODELS[S.chosen]
        if offset is not None:
            st.write(f'**전량 주입 조건 비교:** {S.chosen} 예측 **{full_pressure + offset:.1f} MPa** / 시나리오 기준 **{full_pressure:.1f} MPa**')
        st.caption('상태방정식은 CO₂의 상태를 추정하는 데 쓰입니다. 실제 저장층 압력과 누출 위험은 암석 특성, 주입 속도, 유체 흐름 등도 함께 고려해야 합니다.')
        st.button('같은 임무 다시 시도', on_click=accept)
        st.button('새 임무 받기', on_click=start_mission)

