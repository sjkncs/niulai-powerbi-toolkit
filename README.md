# 牛来 Power BI 行情与模板

`source/` 提供 5 页行情报表的可编辑 PBIP、PBIR 和 TMDL，包括全市场快照及周、月、季度、年行情。打开 `source/牛来行情同步.pbip`。在其他电脑使用时，将 `source/Live.SemanticModel/definition/tables` 中两个 `File.Contents` 路径改为本机数据目录。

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
