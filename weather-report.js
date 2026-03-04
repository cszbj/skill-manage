const { Document, Packer, Paragraph, TextRun, HeadingLevel } = require("docx");
// 北京今天天气报告
const { Document, Packer, Paragraph, TextRun, HeadingLevel } = require("docx");

// 解析天气数据
const weatherData = {
    current: {
        time: "2026-02-28T11:30",
        temperature: 1.3,
        feelsLike: -1.9,
        precipitation: 0.00,
        weatherCode: 71,
        windSpeed: 4.7,
        windDirection: 157
    },
    daily: {
        date: "2026-02-28",
        maxTemp: 3.4,
        minTemp: 0.4,
        precipitationSum: 1.60,
        maxWindSpeed: 6.6
    }
};

// 创建文档
const doc = new Document({
    sections: [{
        properties: {},
        children: [
            // 标题
            new Paragraph({
                text: "北京今日天气报告",
                heading: HeadingLevel.TITLE,
                alignment: "center",
                spacing: {
                    after: 400
                }
            }),
            
            // 基本信息
            new Paragraph({
                text: "报告日期：2026年2月28日",
                spacing: {
                    before: 300,
                    after: 200
                }
            }),
            
            // 当前天气状况
            new Paragraph({
                text: "当前天气状况",
                heading: HeadingLevel.HEADING_1,
                spacing: {
                    before: 400,
                    after: 200
                }
            }),
            
            new Paragraph({
                text: `观测时间：${weatherData.current.time}`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `当前温度：${weatherData.current.temperature}°C (体感温度：${weatherData.current.feelsLike}°C)`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `降水量：${weatherData.current.precipitation}mm`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `风速：${weatherData.current.windSpeed} km/h，风向：${weatherData.current.windDirection}°`,
                spacing: {
                    after: 200
                }
            }),
            
            // 今日天气概况
            new Paragraph({
                text: "今日天气概况",
                heading: HeadingLevel.HEADING_1,
                spacing: {
                    before: 400,
                    after: 200
                }
            }),
            
            new Paragraph({
                text: `最高温度：${weatherData.daily.maxTemp}°C`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `最低温度：${weatherData.daily.minTemp}°C`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `总降水量：${weatherData.daily.precipitationSum}mm`,
                spacing: {
                    after: 100
                }
            }),
            
            new Paragraph({
                text: `最大风速：${weatherData.daily.maxWindSpeed} km/h`,
                spacing: {
                    after: 200
                }
            }),
            
            // 天气总结
            new Paragraph({
                text: "天气总结",
                heading: HeadingLevel.HEADING_1,
                spacing: {
                    before: 400,
                    after: 200
                }
            }),
            
            new Paragraph({
                text: "今天北京天气较冷，气温在0-4°C之间，有轻微降水。建议外出时注意保暖，携带雨具。",
                spacing: {
                    after: 200
                }
            })
        ]
    }]
});

// 生成文档
Packer.toBuffer(doc).then(buffer => {
    const fs = require('fs');
    fs.writeFileSync('北京天气报告.docx', buffer);
    console.log('✅ 天气报告已生成：北京天气报告.docx');
}).catch(error => {
    console.error('生成文档时出错：', error);
});
