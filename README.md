# π Adaptive Compute（2進数・生バイナリ出力）

Chudnovsky級数のBinary SplittingをFLINT/GMPで計算し、Arbの区間演算で結果を認証する円周率計算プログラムです。計算精度は2進bit数で指定し、結果をpacked raw binaryとして出力します。

## 計算方式

- Chudnovsky級数のBinary Splittingで整数中間値 `P`、`Q`、`T` を計算します。
- 大きな部分木はOpenMPで並列処理します。
- Arbの区間演算により、`floor(π × 2^n)` の上下限が一致することを確認します。
- 推定器は各実行の開始bit数・終了bit数・実測時間を記録し、チェックポイントからの追加計算コストを学習して次回の追加bit数を決めます。総bit数を最初から計算した時間として扱いません。
- 推定にはBinary Splittingの計算量近似を使い、直近7回の実測コスト比の中央値から目標時間内の追加bit数を求めます。初回は8,000bitで測定し、実測が少ない間は前回増分の8倍を上限に外挿します。

## 実行

GitHub Actionsの **Adaptive π (binary)** を選び、**Run workflow** を実行します。手動入力はありません。

## 出力形式

- Cプログラムの引数は `BINARY_BITS OUTPUT CHECKPOINT` です。
- `n` bitの小数精度に対し、πの整数部2bitと小数部n bitを連結し、byte境界まで末尾を0でpaddingしたbig-endian生バイナリを出力します。
- 計算結果の作業ファイルは `pi-binary.bin`。Releaseには `pi-binary-part1.bin` 以降の分割ファイルを保存します。
- `state.json` は開始bit数・終了bit数・実測秒数を含む増分計算の測定履歴と次回計画を保持し、`checkpoint.partN` とmanifestはBinary Splittingの途中状態を保持します。旧形式の総bit数ベースの測定履歴は新しい推定器では使用しません。

## 検証

Workflowは32bitの小規模計算を実行し、出力を既知のπ binary prefixと照合してから本計算します。大規模計算・Release保存・次回Workflow起動までの実運用確認は、変更後のActions実行結果で判定してください。