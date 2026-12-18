# π Adaptive Compute（2進数・生バイナリ出力）

GitHub Actions上でFLINT/GMPとChudnovsky級数のBinary Splittingを使い、円周率を高精度計算するプロジェクトです。目標形式は、文字列化や進数変換を行わない2進数の生バイナリです。

## 計算方式

- Chudnovsky級数をBinary Splittingで計算し、整数中間値 `P`、`Q`、`T` を使用します。
- Arbの区間演算で結果の精度を確認します。
- Binary Splittingの大きな部分木はOpenMPで並列処理します。
- GitHub Actionsの実測時間を使い、次回の計算精度を推定します。
- Workflowは手動入力なしで起動し、計算後に次回のWorkflowを起動する構成です。

## Workflow

GitHub Actionsの **Adaptive π (binary)** を選び、**Run workflow** を実行します。

WorkflowはRelease `pi-progress` から状態ファイルとcheckpointを復元し、計算後に更新内容をReleaseへ保存する設計です。

## 出力形式（目標仕様）

- 進数：2進数
- 形式：文字列ではなく生バイナリ
- ファイル名：`pi-binary.bin`
- 計算精度：状態ファイルに記録するbinary bit数
- checkpoint：`checkpoint.part1` などに分割し、manifestを使って復元

生バイナリには文字コードや区切り文字がありません。読み取る際は、精度（bit数）、バイト順、πの整数部を含むかどうか、末尾のpadding bit数を別途把握する必要があります。

## 現状と検証上の注意

README更新時点で、Workflowのbinary表記とCプログラムの実装に不整合があります。Cプログラムはまだ16進桁数を引数に取り、16進文字列を生成してテキストファイルへ出力しています。また、Workflow内の出力ファイル名・分割スクリプト・検証コマンドもbinary形式と一致していない箇所があります。

したがって、現時点では「2進生バイナリ出力が完成・検証済み」とは扱いません。GitHub Actionsでのコンパイル、既知値テスト、Releaseへの保存とcheckpoint復元を確認する必要があります。