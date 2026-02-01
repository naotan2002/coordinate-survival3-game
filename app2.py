import streamlit as st
import random

# --- クラス定義：敵基地 (ロジックはほぼそのまま流用) ---
class EnemyBase:
    """
    敵基地を表すクラス
    """
    def __init__(self, coordinate, rank_name):
        self.coordinate = coordinate
        self.rank_name = rank_name
        self.is_active = True

        # ランクに応じたパラメータ設定
        if rank_name == "要塞(強)":
            self.loot_fuel = 60
            self.attack_power = 50
        elif rank_name == "駐屯地(中)":
            self.loot_fuel = 40
            self.attack_power = 30
        else: # 監視塔(小)
            self.loot_fuel = 20
            self.attack_power = 15

    def calculate_damage(self, player_x):
        """プレイヤーとの距離からダメージを計算する"""
        distance = abs(self.coordinate - player_x)
        if distance == 0:
            return 0
        # 距離が近いほどダメージ大 (距離10以上はダメージなし)
        damage_cap = self.attack_power // (2 ** (distance - 1)) if distance < 10 else 0

        if damage_cap >= 1:
            return random.randint(1, damage_cap)
        else:
            return 0

    def get_info(self):
        return f"[{self.rank_name} @ X={self.coordinate}]"

# --- ゲーム設定定数 ---
MAX_DISTANCE = 100
BASE_COST = 5
MOVE_LIMIT = 15

# --- 初期化関数 ---
def init_game():
    """ゲームの状態を初期化する"""
    st.session_state.current_x = 0
    st.session_state.fuel = 100
    st.session_state.turn = 1
    st.session_state.game_over = False
    st.session_state.game_result = ""
    st.session_state.logs = [] # 行動ログ
    
    # 敵の配置ロジック
    enemies = []
    ranks = ["要塞(強)", "駐屯地(中)", "監視塔(小)"]
    
    # 前半エリア (X=1 ～ 50)
    num_enemies_first = random.randint(3, 5)
    locs_first = random.sample(range(1, 51), num_enemies_first)
    # 後半エリア (X=51 ～ 100)
    num_enemies_second = random.randint(3, 5)
    locs_second = random.sample(range(51, 101), num_enemies_second)
    
    all_locs = locs_first + locs_second
    for loc in all_locs:
        rank = random.choice(ranks)
        enemies.append(EnemyBase(loc, rank))
    
    st.session_state.enemies = enemies
    st.session_state.total_enemies = len(enemies)
    
    # 開始メッセージ
    add_log(f"ゲーム開始！ 敵基地総数: {len(enemies)}箇所")

def add_log(message):
    """ログを追加する（新しいものが上に来るように）"""
    st.session_state.logs.insert(0, message)

# --- メインアプリ ---
def main():
    st.set_page_config(page_title="座標サバイバル", page_icon="📍")
    
    st.title("📍 座標サバイバル：可変コスト版")
    st.markdown(f"""
    **ルール**:
    X=0からスタートし、燃料が尽きる前に **X={MAX_DISTANCE}** を目指せ。
    - 移動コスト: 基本{BASE_COST} + 移動距離
    - ヒント: 同じ座標の敵基地を制圧すると燃料回復。近くを通ると攻撃を受ける。
    """)

    # セッション状態の初期化
    if 'current_x' not in st.session_state:
        init_game()

    # --- ステータス表示エリア ---
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="現在地 (X)", value=st.session_state.current_x, delta=f"Goal: {MAX_DISTANCE}")
    with col2:
        fuel_color = "normal"
        if st.session_state.fuel < 30: fuel_color = "inverse"
        st.metric(label="燃料残量", value=st.session_state.fuel)
    with col3:
        st.metric(label="ターン数", value=st.session_state.turn)

    # 燃料ゲージ（視覚化）
    fuel_progress = max(0, min(100, st.session_state.fuel)) / 100
    st.progress(fuel_progress, text=f"Fuel: {st.session_state.fuel}")

    # 簡易マップ（視覚化）
    map_text = ""
    pos_percent = int((st.session_state.current_x / MAX_DISTANCE) * 20)
    map_bar = ["・"] * 21
    if 0 <= pos_percent <= 20:
        map_bar[pos_percent] = "🚗"
    map_bar[-1] = "🏁"
    st.text("Map: " + "".join(map_bar))

    st.divider()

    # --- ゲーム進行エリア ---
    if not st.session_state.game_over:
        with st.form(key='move_form'):
            move = st.number_input(
                f"移動距離を入力 (-{MOVE_LIMIT} 〜 +{MOVE_LIMIT})",
                min_value=-MOVE_LIMIT,
                max_value=MOVE_LIMIT,
                value=5,
                step=1
            )
            submit_button = st.form_submit_button(label='移動する')

        if submit_button:
            if move == 0:
                st.warning("0以外の距離を入力してください。")
            else:
                process_turn(move)
                st.rerun() # 画面更新
    
    else:
        # ゲーム終了時の表示
        if "CLEAR" in st.session_state.game_result:
            st.success(f"🎉 {st.session_state.game_result}")
            st.balloons()
        else:
            st.error(f"💀 {st.session_state.game_result}")

        if st.button("もう一度挑戦する"):
            init_game()
            st.rerun()

        # 答え合わせ（敵配置レポート）
        st.subheader("🕵️‍♂️ 敵基地 配置レポート")
        sorted_enemies = sorted(st.session_state.enemies, key=lambda x: x.coordinate)
        
        enemy_data = []
        for e in sorted_enemies:
            status = "撃破済" if not e.is_active else "残存"
            enemy_data.append({
                "座標(X)": e.coordinate,
                "ランク": e.rank_name,
                "状態": status,
                "燃料": e.loot_fuel
            })
        st.dataframe(enemy_data)

    # --- ログ表示エリア ---
    st.divider()
    st.subheader("📜 行動ログ")
    for log in st.session_state.logs:
        st.text(log)

# --- ターン処理ロジック ---
def process_turn(move):
    current_x = st.session_state.current_x
    fuel = st.session_state.fuel
    
    # 区切り線
    add_log(f"--- 第{st.session_state.turn}ターン ---")

    # 移動処理
    prev_x = current_x
    current_x += move
    if current_x < 0:
        current_x = 0
        add_log("これ以上後ろには下がれません。現在地: 0")
    
    st.session_state.current_x = current_x

    # 移動コスト計算
    move_cost = BASE_COST + abs(move)
    fuel -= move_cost
    add_log(f"移動: {prev_x} → {current_x} (コスト: -{move_cost})")

    # 燃料切れ判定
    if fuel <= 0:
        st.session_state.fuel = 0
        st.session_state.game_result = "GAME OVER (燃料切れ)"
        st.session_state.game_over = True
        return

    # 敵基地とのインタラクション
    active_enemies = [e for e in st.session_state.enemies if e.is_active]
    total_damage = 0
    
    for enemy in active_enemies:
        dist = abs(current_x - enemy.coordinate)

        # A. 敵基地を制圧 (同じ座標)
        if dist == 0:
            loot = enemy.loot_fuel
            fuel += loot
            enemy.is_active = False
            add_log(f"★ 敵基地制圧！ {enemy.rank_name} を発見！ 燃料奪取: +{loot}")

        # B. 敵基地からの攻撃
        else:
            damage = enemy.calculate_damage(current_x)
            if damage > 0:
                total_damage += damage
                direction = "前方" if enemy.coordinate > current_x else "後方"
                add_log(f"！！敵襲！！ {direction}(X={enemy.coordinate})から攻撃: -{damage}")

    # ダメージ適用
    if total_damage > 0:
        fuel -= total_damage
        add_log(f"警告: 合計 -{total_damage} のダメージを受けました！")
    else:
        add_log("周囲に敵の気配なし。")

    st.session_state.fuel = fuel

    # ダメージによる死亡判定
    if fuel <= 0:
        st.session_state.fuel = 0
        st.session_state.game_result = "GAME OVER (撃沈)"
        st.session_state.game_over = True
        return

    # ゴール判定
    if current_x >= MAX_DISTANCE:
        st.session_state.game_result = f"MISSION COMPLETE! (燃料残: {fuel})"
        st.session_state.game_over = True
        return

    st.session_state.turn += 1

if __name__ == "__main__":
    main()