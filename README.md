# π Adaptive Compute（16進数）

GitHub Actions上でFLINT/ArbとChudnovsky級数のBinary Splittingを使い、円周率を16進数で直接計算・出力します。10進数への変換は行いません。

## 動作

- `workflow_dispatch`で起動します。入力項目はありません。
- Chudnovsky級数のBinary Splittingで整数中間値 P,Q,T を計算します。\n- `pi-checkpoint.dat` に処理済み項数と P,Q,T を保存し、次回はその項数から先の級数項だけを計算して合成します。\n- Arbの区間演算で要求された16進桁を取り出し、上下限が一致することを確認します。
- 既知の16進数列（`3.243f6a8885a308d313198a2e03707344`）との照合を行ってから本計算します。
- 実測時間を使って次回の計算桁数を推定し、20分を目標に連続実行します。
- 計算結果と `pi-checkpoint.dat` は `pi-progress` Releaseに保存します。checkpointは計算再開用の正確な級数集約値です。
- 1回の計算が20分以内に完了することを保証するものではありません。

## 起動

GitHubのActionsから **Adaptive π (hexadecimal)** を選び、**Run workflow** を実行します。

## 保存形式

Release `pi-progress` に16進数の小数部分を保存します。ファイル名は `pi-hex-開始桁-終了桁.txt` 形式で、各ファイルには16進数字のみを格納します。状態と実測ログは `state.json`、`calculation.log` です。

## 注意

再開用checkpointはChudnovsky級数の整数中間値を保存します。コード変更後のGitHub Actionsによるコンパイル・既知桁照合・大規模計算・Release再開動作の検証が必要です。
