# π Adaptive Compute（2進数・生バイナリ出力）

Chudnovsky級数のBinary SplittingをFLINT/GMPで計算し、Arbの区間演算で結果を認証する円周率計算プログラムです。計算精度は2進bit数で指定し、結果をpacked raw binaryとして出力します。

## 計算方式

- Chudnovsky級数のBinary Splittingで整数中間値 `P`、`Q`、`T` を計算します。
- 大きな部分木はOpenMPで並列処理します。
- Arbの区間演算により、`floor(π × 2^n)` の上下限が一致することを確認します。
- 実測時間を使う推定器が次回のbit精度を計画し、Workflowは計算後に次回の実行を起動します。

## 実行

GitHub Actionsの **Adaptive π (binary)** を選び、**Run workflow** を実行します。手動入力はありません。

## 出力形式

- Cプログラムの引数は `BINARY_BITS OUTPUT CHECKPOINT` です。
- `n` bitの小数精度に対し、πの整数部2bitと小数部n bitを連結し、byte境界まで末尾を0でpaddingしたbig-endian生バイナリを出力します。
- 計算結果の作業ファイルは `pi-binary.bin`。Releaseには `pi-binary-part1.bin` 以降の分割ファイルを保存します。
- `state.json` はbit精度と実測時間、`checkpoint.partN` とmanifestはBinary Splittingの途中状態を保持します。

## 検証

Workflowは32bitの小規模計算を実行し、出力を既知のπ binary prefixと照合してから本計算します。大規模計算・Release保存・次回Workflow起動までの実運用確認は、変更後のActions実行結果で判定してください。