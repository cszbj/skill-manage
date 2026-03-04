const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell } = require('docx');

// 北京天气数据
const weatherData = {
  current: {
    time: "2026-02-28T09:30",
    temperature: 0.8,
    feelsLike: -2.3,
    precipitation: 0.10,
    weatherCode: 71,
    windSpeed: 5.1,
    windDirection: 129
  },
  daily: [
    { date: "2026-02-28", maxTemp: 3.4, minTemp: 0.4, precipitation: 1.60, maxWind: 6.6 },
    { date: "2026-03-01", maxTemp: 6.3, minTemp: -0.5, precipitation: 0.00, maxWind: 4.5 },
    { date: "2026-03-02", maxTemp: 7.2, minTemp: 2.1, precipitation: 0.00, maxWind: 11.7 },
    { date: "2026-03-03", maxTemp: 12.2, minTemp: 1.0, precipitation: 0.10, maxWind: 10.1 },
    { date: "2026-03-04", maxTemp: 6.0, minTemp: -1.0, precipitation: 2.70, maxWind: 9.8 },
    { date: "2026-03-05", maxTemp: 3.3, minTemp: -1.5, precipitation: 7.80, maxWind: 9.3 },
    { date: "2026-03-06", maxTemp: 6.2, minTemp: -3.1, precipitation: 0.00, maxWind: 8.9 }
  ]
};

// 创建文档
const doc = new Document({
  sections: [{
    properties: {},
    children: [
      // 标题
      new Paragraph({
        children: [
          new TextRun({
            text: "北京天气报告",
            bold: true,
            size: 32,
          }),
        ],
        heading: HeadingLevel.TITLE,
        alignment: AlignmentType.CENTER,
        spacing: {
          after: 400,
        },
      }),
      
      // 生成时间
      new Paragraph({
        children: [
          new TextRun({
            text: `生成时间：${new Date().toLocaleString('zh-CN')}`,
            size: 24,
          }),
        ],
        alignment: AlignmentType.CENTER,
        spacing: {
          after: 300,
        },
      }),

      // 当前天气情况
      new Paragraph({
        children: [
          new TextRun({
            text: "一、当前天气情况",
            bold: true,
            size: 28,
          }),
        ],
        heading: HeadingLevel.HEADING_1,
        spacing: {
          after: 200,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: `观测时间：${weatherData.current.time}`,
            size: 24,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: `温度：${weatherData.current.temperature}°C (体感温度：${weatherData.current.feelsLike}°C)`,
            size: 24,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: `降水量：${weatherData.current.precipitation}mm`,
            size: 24,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: `风速：${weatherData.current.windSpeed} km/h (风向：${weatherData.current.windDirection}°)`,
            size: 24,
          }),
        ],
        spacing: {
          after: 300,
        },
      }),

      // 未来7天天气预报
      new Paragraph({
        children: [
          new TextRun({
            text: "二、未来7天天气预报",
            bold: true,
            size: 28,
          }),
        ],
        heading: HeadingLevel.HEADING_1,
        spacing: {
          after: 200,
        },
      }),

      // 创建天气表格
      new Table({
        width: {
          size: 100,
          type: "pct",
        },
        rows: [
          // 表头
          new TableRow({
            children: [
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: "日期",
                        bold: true,
                        size: 24,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: "最高温度",
                        bold: true,
                        size: 24,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: "最低温度",
                        bold: true,
                        size: 24,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: "降水量",
                        bold: true,
                        size: 24,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: "最大风速",
                        bold: true,
                        size: 24,
                      }),
                    ],
                  }),
                ],
              }),
            ],
          }),

          // 表格数据
          ...weatherData.daily.map(day => new TableRow({
            children: [
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: day.date,
                        size: 22,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: `${day.maxTemp}°C`,
                        size: 22,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: `${day.minTemp}°C`,
                        size: 22,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: `${day.precipitation}mm`,
                        size: 22,
                      }),
                    ],
                  }),
                ],
              }),
              new TableCell({
                children: [
                  new Paragraph({
                    children: [
                      new TextRun({
                        text: `${day.maxWind} km/h`,
                        size: 22,
                      }),
                    ],
                  }),
                ],
              }),
            ],
          })),
        ],
      }),

      // 天气总结
      new Paragraph({
        children: [
          new TextRun({
            text: "三、天气总结",
            bold: true,
            size: 28,
          }),
        ],
        heading: HeadingLevel.HEADING_1,
        spacing: {
          after: 200,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: "未来一周天气趋势：",
            size: 24,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: "• 前期（2月28日-3月2日）：气温较低，偶有小雨，建议注意保暖。",
            size: 22,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: "• 中期（3月3日）：气温明显回升，天气转好，适合户外活动。",
            size: 22,
          }),
        ],
        spacing: {
          after: 100,
        },
      }),

      new Paragraph({
        children: [
          new TextRun({
            text: "• 后期（3月4日-6日）：气温下降，3月5日有较强降水，建议携带雨具。",
            size: 22,
          }),
        ],
        spacing: {
          after: 300,
        },
      }),

      // 数据来源
      new Paragraph({
        children: [
          new TextRun({
            text: "数据来源：Open-Meteo天气API",
            size: 18,
            italics: true,
          }),
        ],
        alignment: AlignmentType.CENTER,
        spacing: {
          before: 400,
        },
      }),
    ],
  }],
});

// 生成文档
Packer.toBuffer(doc).then((buffer) => {
  require('fs').writeFileSync('北京天气报告.docx', buffer);
  console.log('✅ 北京天气报告已生成：北京天气报告.docx');
});
