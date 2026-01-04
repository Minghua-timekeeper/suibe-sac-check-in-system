# -*- coding: utf-8 -*-
"""
Created on Wed Nov  16 12:17:36 2022

@author: ZW
"""
# 参考下列步骤要求，完成pandas数据整理练习：
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt    #导入matplotlib模块
from pylab import mpl  #导入子模块mpl
mpl.rcParams['font.sans-serif']=['SimHei'] #以黑体字显示中文
mpl.rcParams['axes.unicode_minus']=False #解决保存图像是负号‘_’为显示方块的问题

#%% 1）连接AKshare数据库（或者其他数据库），查找并下载上证50指数成分股的信息，存放到数据框文件sz50_comp中；
import akshare as ak
sz50_comp = ak.index_stock_cons_csindex(symbol="000016")  #下载sz50成分股

#%% 2）根据sz50_comp中的成分股名单，查找并下载这些股票的行业信息（申万、中信、证监会等任意一种行业分类都可以）；根据行业信息，画出上证50成分股的行业分布饼图。
num = 0
for i in sz50_comp['成分券代码']:
    num=num+1
    info_new = ak.stock_individual_info_em(i)  
    info_temp = info_new.set_index('item')
    info_temp = info_temp.T
    if num==1:
        sz50_info = info_temp
    else:
        sz50_info = pd.concat([sz50_info,info_temp],axis=0)
    print( 'sz50数据共计', len(sz50_comp['成分券代码']), '个，目前更新至第',num, '个...')

sz50_info.set_index(['股票代码'],inplace=True)

sz50_inds = sz50_info['股票简称'].groupby(sz50_info['行业']).count()  #根据行业做分类统计,和好用的groupby函数打个招呼
sz50_inds = sz50_inds.to_frame() 
sz50_inds = sz50_inds.rename(columns={'股票简称':'nums'})
sz50_inds['weights'] = sz50_inds['nums']/sz50_inds['nums'].sum()  #计算行业权重

plt.figure(figsize=(16,9))
plt.pie(sz50_inds['weights'],labels=sz50_inds.index,autopct='%2.1f%%')  #autopct 控制饼图内百分比设置,可以使用format '%2.3f'指小数点前后位数:2位整数，3位小数
plt.axis('equal')
plt.legend(loc=1,fontsize=11)
plt.title(u'上证50成分股行业分布图',fontsize=13)


#%% 3）根据sz50_comp中的成分股名单，查找并下载所有股票2022年11月-2023年10月的每周交易数据（后复权数据）；然后将所有股票的数据顺序存放在数据框文件sz50_his_price中；
dt_sta ='20230401'  #起始日期
dt_end ='20240331'   #终止日期  
num = 0
# sz50_his_price=[]
for i in sz50_comp['成分券代码']:
    num=num+1
    price_new = ak.stock_zh_a_hist(i, period="weekly",start_date=dt_sta, end_date=dt_end, adjust="hfq")  # hfq 指的是后复权的数据
    price_new['stock_code'] = i 
    price_new = price_new.set_index('stock_code')    #列转化为行索引
    if num==1:
        sz50_his_price=price_new
    else:
        sz50_his_price=pd.concat([sz50_his_price,price_new],axis=0)
    print( 'sz50数据共计', len(sz50_comp.index), '个，目前更新至第',num, '个...')

#%% 4）构建一个Trin指标，存放在sz50_trin中: (advances/declines) / (advancing volume/declining volume)
dates = sz50_his_price['日期'].unique()
sz50_trin = pd.DataFrame(data=[],index=dates, columns=['trin'])

for i in sz50_trin.index:
    temp = sz50_his_price[sz50_his_price['日期'] == i]
    trin_value = (temp.loc[temp['涨跌幅']<0,['成交额']].sum()/temp.loc[temp['涨跌幅']<0,['成交额']].count())/(temp.loc[temp['涨跌幅']>0,['成交额']].sum()/temp.loc[temp['涨跌幅']>0,['成交额']].count())
    sz50_trin.loc[i,'trin'] = trin_value.iloc[0]

###############################################
# 下面用更简单的算法：
def myTrin(temp):
    trin_value = (temp.loc[temp['涨跌幅']<0,['成交额']].sum()/temp.loc[temp['涨跌幅']<0,['成交额']].count())/(temp.loc[temp['涨跌幅']>0,['成交额']].sum()/temp.loc[temp['涨跌幅']>0,['成交额']].count())
    return trin_value.iloc[0]

sz50_trin2 = sz50_his_price.groupby('日期')[['涨跌幅','成交额']].apply(myTrin)  #雨露均沾的apply函数
sz50_trin2 = sz50_trin2.to_frame()
sz50_trin2.columns = ['trin']

#%% 5）下载上证50指数本身在2022年4月-2023年3月的每周交易数据，画出这个指数的股价蜡烛图。
sz50_index_his_price = ak.index_zh_a_hist(symbol="000016", period="weekly", start_date=dt_sta, end_date=dt_end)
sz50_index_his_price.set_index('日期',inplace=True)  #下载整理指数数据

import mplfinance as mpf

def importData():	# 导入股票数据并整理成固定格式
    df = sz50_index_his_price[['开盘','最高','最低','收盘','成交量']]
    df.rename(columns={'开盘': 'Open', '最高': 'High', '最低': 'Low', '收盘': 'Close', '成交量': 'Volume'}, inplace=True)
    df.index = pd.to_datetime(df.index)    # 转换为日期格式
    return df

df = importData()

kwargs = dict(type='candle', mav=(2, 5, 7), volume=True, title='Stock Price', ylabel='price', ylabel_lower='volume',figratio=(10, 8), figscale=1.3, linecolor='g')
mc = mpf.make_marketcolors(# 设置marketcolors
	up='red', # up:设置K线线柱颜色，up意为收盘价大于等于开盘价
	down='green', # down:与up相反，这样设置与国内K线颜色标准相符
	edge='i', # edge:K线线柱边缘颜色(i代表继承自up和down的颜色)，下同。详见官方文档)
	wick='i', # wick:灯芯(上下影线)颜色
	volume='in', # volume:成交量直方图的颜色
	inherit=True)# inherit:是否继承，选填

mystyle = mpf.make_mpf_style(# 设置图形风格
	gridaxis='both', # gridaxis:设置网格线位置
	gridstyle='-.', # gridstyle:设置网格线线型
	y_on_right=False, # y_on_right:设置y轴位置是否在右
	marketcolors=mc)

mpf.plot(df, **kwargs, style=mystyle) 


#%% 6）将上证50指数收盘价数据和Trin指标拼接在一起，画一张（2*1）的图，上半部分显示上证50指数收盘价，下半部分显示Trin指标。
sz50_his_close = sz50_index_his_price[['收盘']]
sz50_his_close.index = pd.to_datetime(sz50_his_close.index)
sz50_trin.index = pd.to_datetime(sz50_trin.index) 
df = pd.merge(left=sz50_his_close,right=sz50_trin,left_index=True,right_index=True,)

from pylab import mpl  #导入子模块mpl
mpl.rcParams['font.sans-serif']=['SimHei'] #以黑体字显示中文
mpl.rcParams['axes.unicode_minus']=False #解决保存图像是负号‘_’为显示方块的问题
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
plt.figure(figsize=(11,9))
#################
plt.subplot(2,1,1)
plt.plot(df['收盘'],'r-',label=u'上证50收盘价',lw=2.0)
plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(20))  #数据量较大，修改x轴标签过于密集的问题
plt.xticks(fontsize=13,rotation=30)
plt.xlabel(u'日期',fontsize=13)
plt.yticks(fontsize=13)
plt.ylabel(u'点位',fontsize=13,rotation=90)
plt.legend(loc=0,fontsize=13)
plt.grid(1)
##################
plt.subplot(2,1,2)
plt.plot(df[['trin']],label=u'trin指标',lw=2.0)
plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(20))  #数据量较大，修改x轴标签过于密集的问题
plt.xticks(fontsize=13,rotation=30)
plt.xlabel(u'日期',fontsize=13)
plt.yticks(fontsize=13)
plt.ylabel(u'trin指标值',fontsize=13,rotation=90)
plt.legend(loc=0,fontsize=13)
plt.grid(1)
# 调节子图之间的距离
plt.subplots_adjust(wspace=0, hspace=0)
plt.show()


#%% 下面是chat-GPT帮我给作业6）做的中文注释
from pylab import mpl  # 导入子模块mpl
mpl.rcParams['font.sans-serif']=['SimHei'] # 以黑体字显示中文
mpl.rcParams['axes.unicode_minus']=False # 解决保存图像是负号‘_’为显示方块的问题
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
plt.figure(figsize=(11,9))  # 创建一个11x9的图像

# 第一个子图
plt.subplot(2,1,1)  # 创建一个2行1列的子图，当前选中第1个子图
plt.plot(df['收盘'],'r-',label=u'上证50收盘价',lw=2.0)  # 绘制收盘价的折线图，红色实线，标签为'上证50收盘价'，线宽为2.0
plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(4))  # 设置x轴标签的间隔为4
plt.xticks(fontsize=13,rotation=30)  # 设置x轴标签的字体大小为13，旋转角度为30度
plt.xlabel(u'日期',fontsize=13)  # 设置x轴标签为'日期'，字体大小为13
plt.yticks(fontsize=13)  # 设置y轴标签的字体大小为13
plt.ylabel(u'点位',fontsize=13,rotation=90)  # 设置y轴标签为'点位'，字体大小为13，旋转角度为90度
plt.legend(loc=0,fontsize=13)  # 显示图例，位置为自动选择最佳位置，字体大小为13
plt.grid()  # 显示网格线

# 第二个子图
plt.subplot(2,1,2)  # 创建一个2行1列的子图，当前选中第2个子图
plt.plot(df[['trin']],label=u'trin指标',lw=2.0)  # 绘制trin指标的折线图，标签为'trin指标'，线宽为2.0
plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(4))  # 设置x轴标签的间隔为4
plt.xticks(fontsize=13,rotation=30)  # 设置x轴标签的字体大小为13，旋转角度为30度
plt.xlabel(u'日期',fontsize=13)  # 设置x轴标签为'日期'，字体大小为13
plt.yticks(fontsize=13)  # 设置y轴标签的字体大小为13
plt.ylabel(u'trin指标值',fontsize=13,rotation=90)  # 设置y轴标签为'trin指标值'，字体大小为13，旋转角度为90度
plt.legend(loc=0,fontsize=13)  # 显示图例，位置为自动选择最佳位置，字体大小为13
plt.grid()  # 显示网格线

plt.subplots_adjust(wspace=0, hspace=0)  # 调节子图之间的距离，水平方向和垂直方向的间距都为0
plt.show()  # 显示图像
