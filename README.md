# 牛来 Power BI 行情与模板

`source/` 提供 8 页可编辑行情报表。前三页是市场份额、板块对比和行情趋势，后面是全市场快照及周、月、季度、年行情。打开 `source/牛来行情同步.pbip`。在其他电脑使用时，将 `source/Live.SemanticModel/definition/tables` 中两个 `File.Contents` 路径改为本机数据目录。

本机 41 页完整版包含第三方模板。重建下方 38 页项目时，将输出目录设为仓库下的 `local/完整版`，再运行 `py -3 scripts/add_market_overviews.py` 添加三张行情看板。

盘中运行 `py -3 scripts/niulai_sync_data.py --fetch --snapshot-only` 更新当日全市场快照。现有部署在工作日 09:30–11:30、13:00–15:00 每五分钟采集一次，15:15 运行 `--fetch` 补齐周期行情。打开的报表由本机刷新任务读取 CSV。

完整排版保留原有 37 页并增加全市场快照。已有完整 PBIX 和模型导出时，可以在本地生成可编辑项目：

```powershell
py -3 scripts/niulai_prepare_project.py <38页PBIX> <model.bim> <输出目录>
```

`scripts/niulai_export_model.ps1` 可从已载入两张行情表的 Power BI Desktop 进程导出模型。旧 AllDemo 页引用原作者的 Excel，重新刷新这些页需要对应工作簿。保留原始 PBIX 可查看原有布局和已导入数据。

`scripts/niulai_sync_data.py` 由本机牛来采集组件生成两张 CSV，快照按采集日归档，日线按周、月、季度、年汇总。汇总覆盖已有日线的证券样本。联网采集依赖本机 `niulai-da-pack/scripts/fetch_niulai_snapshot.py` 和已有会话。此仓库提供转换和刷新脚本，站点认证和实际行情归档保存在本机。

## 可编辑模板

```powershell
py -3 scripts/niulai_templates.py local/Microsoft
```

下载器从固定提交获取原始 PBIX。下载后可在 Power BI Desktop 编辑图表、字段和模型，或另存 PBIP 查看定义和 DAX。模板用途、来源和本地 AllDemo 索引见 [模板目录](templates/README.md)。
