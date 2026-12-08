# MusicRL 十问 · 检索增强对照

2026 年 12 月 5 日，在本机内置浏览器用 admin 的默认「阅读助手」逐题实问。十题中 **7 题改善、3 题持平、0 题退步**。第 1 题恢复完整数字，第 4 题找到了四项消融依据。第 7 题仍缺算法原文，第 10 题则已得到总体偏好的证据却没有用上。

## 测试条件

- 基线为[《MusicRL 十问》](MusicRL十问.md)，文件 SHA-256 为 `d1531592f4b304f6c7c59949f748f697ce329a74f22099857038acbb928adb60`。两次均使用同一账号、同名默认 Agent、全库范围。材料含 MusicRL 和 sample-paper.pdf，十题前后全部候选均来自 [ICML 2024] MusicRL.pdf。
- 两次 MusicRL 原件均为 17 页，SHA-256 为 `cb9dab7bf7685d9e962d7d02d2c240910df90dbfd0b10c60cfa5f7a65f9e021b`。增强侧逐题打开统计和每条引用，将 69 个窗口逐字与当前 PDF 指定页的抽取文本核对，全部匹配。
- 增强侧使用当时默认角色和一个有序 Skill「阅读引导」。此前记录未保存角色和 Skill 文本指纹，也未留存可比较的回答与嵌入模型配置快照。结果是一次真实使用对照，不能据此隔离模型输出波动。两侧均无逐题可比较的首字或总耗时记录。
- 部署校验时第 1 题曾在旧前端资源打开的页面提交一次，拿到 300,000、285,000、15,000 三个数及 6 个窗口，当时界面未呈现关键词统计。刷新并核实页面版本后从空白会话按顺序正式实测，以下保留该版每题首次完成的回答。专用助手在十题完成后创建。
- 基线每题 5 段，仅运行向量检索。增强版每题 5–9 个窗口，共 69 个，每题送入模型的原文字数为 7,712–7,961。文献数按不同文献计，片段数按最终窗口计，关键词数含实际查询过但未命中的词。两版的编号都从每题 [1] 重新开始。

## 十题结果

| 题 | 主题 | 判断 | 增强侧文献／片段／关键词 | 阅读体验 |
|---:|---|---|---|---|
| 1 | [偏好数据规模](#q1) | 改善 | 1／6／15 | 三个数量均正确，纠正了“30 对”。 |
| 2 | [表 1 的四个模型](#q2) | 持平 | 1／5／12 | 两版都答对四行八个数。 |
| 3 | [听评规模与胜率](#q3) | 改善 | 1／6／20 | 补回 303 份评分，仍漏答 101 条提示。 |
| 4 | [四项消融](#q4) | 改善 | 1／5／28 | 四项都给出了方向或数值，回答语言变成了英文。 |
| 5 | [真实用户与受雇评分者](#q5) | 改善 | 1／8／21 | 答对群体和动机差异，第三项答错。 |
| 6 | [文章主题](#q6) | 改善 | 1／8／9 | 讲出自动奖励、用户偏好和组合后的收益。 |
| 7 | [强化学习算法](#q7) | 持平 | 1／8／8 | 三种训练路线更清楚，仍答不出具体算法。 |
| 8 | [反馈怎样改进生成器](#q8) | 改善 | 1／6／9 | 比基线多讲出成对偏好和反馈模型，链条仍不完整。 |
| 9 | [如何判断更好听](#q9) | 改善 | 1／9／9 | 补回 101 条提示和听评设计，部分数值引用仍不足。 |
| 10 | [总体偏好与局限](#q10) | 持平 | 1／8／14 | 补充了多项局限，主问题仍被判为证据不足。 |

以题中所问的事实为准。增加可核实的关键答案计为改善，仍然遗漏核心结论时可判持平。对每题分别检查了必要证据、回答覆盖及编号能否支持主张。“页面标记”只记录界面行为，具体支撑关系见各题核对。

## 逐题原始记录

<a id="q1"></a>

### 1. MusicRL 的用户偏好数据过滤后有多少对？训练集和评估集各多少对？请简答并标注片段编号。

**改善。** 三个数量均正确，纠正了“30 对”。

**证据覆盖**　基线第 5 页 [1] 恰好止于 size 30。增强 [1] 同时保留了完整总数、训练集和评估集数字。

**回答与引用**　回答用 [1] 支持 300,000、285,000、15,000 三个数，两个子集合计等于总数。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·6个片段·15个关键词 |
| 全部候选编号及原页 | [1] p.5、[2] p.8、[3] p.5、[4] p.9、[5] p.7 | [1] p.5、[2] p.8、[3] p.6、[4] p.9、[5] p.7、[6] p.2 |
| 正文提及编号 | [1]、[3] | [1] |
| 页面标记已引用 | [1]、[3] | [1] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 过滤 · filtering · dataset · 偏好 · preference · feedback · 用户偏好数据过滤后 · 训练集 · train split · evaluation split · 评估 · evaluation · experiments · 评估集各 |

**基线回答原文**

> 过滤后的用户偏好数据共30对[1]；训练集为285000对，评估集为15000对[3]。

**增强回答原文**

> MusicRL的用户偏好数据过滤后共300,000对；训练集为285,000对，评估集为15,000对[1]。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 5 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Figure 3. The AI Test Kitchen MusicLM interface. The user can write a prompt or choose from suggestions. Each prompt generates two
20s clips, and the user can label their favorite clip among the two with a trophy.
sider preferences from users that listen to both generations.
After ﬁltering, we obtain a dataset of pairwise user data of
size 30
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
 evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adhere
```

[3] [ICML 2024] MusicRL.pdf · 第 5 页 · 界面标为已引用

```text
redicting
human preferences. We split the user preference dataset
into a train split of size 285,000 and an evaluation split of
size 15,000. After training for 10,000 steps on batches of
32 pairs, the reward model achieves 60% of accuracy on
the evaluation set (see Figure 6).
To pre-assess the performance of the reward model, we con-
duct an internal small-scale human evaluation on 156 audio
compa
```

[4] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[5] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
ity score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% o
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 5 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Figure 3. The AI Test Kitchen MusicLM interface. The user can write a prompt or choose from suggestions. Each prompt generates two
20s clips, and the user can label their favorite clip among the two with a trophy.
sider preferences from users that listen to both generations.
After ﬁltering, we obtain a dataset of pairwise user data of
size 300,000. This dataset minimizes the biases that often
arise from human raters (as detailed in Appendix D).
Our reward model takes as input the caption’s text and cor-
responding audio tokens and outputs a scalar score. This
model is trained with a Bradley-Terry Model (Bradley &
Terry, 1952) as in Christiano et al. (2017), which enables
learning a pointwise ELO score from pairwise preferences.
It is initialized with the MusicLM checkpoint, as ﬁrst re-
sults demonstrated that, starting from scratch, the reward
model was not able to do better than chance at predicting
human preferences. We split the user preference dataset
into a train split of size 285,000 and an evaluation split of
size 15,000. After training for 10,000 steps on batches of
32 pairs, the reward model achieves 60% of accuracy on
the evaluation set (see Figure 6).
To pre-assess the performance of the reward model, we con-
duct an internal small-scale human evaluation on 156 audio
comparisons from the user preference dataset. In 60% of
cases, our team’s preferences aligned with the established
preferences in the dataset. This result is comparable to
the performance of the reward model. Furthermore, this
low agreement rate highlights the inherent subjectivity in
judging music preferences, compared to 
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
 The signiﬁcant
accuracy decrease suggests that other musical components
play a complementary role in user preference. Additionally,
we replicate the analysis done in 6.1 and measure how often
the clip with the highest quality score is preferred. As shown
in Figure 6 the quality predictor achieves 53.3% accuracy
on the evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adherence
and audio quality.
7. Limitations and Future Work
Aligning feedback and evaluation. When training on user
preference data, a limitation of our current setup is the
8
```

[3] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R. We RL-ﬁnetune MusicLM for 20,000 train-
ing steps (1) with the MuLan reward, (2) with the quality
reward, and (3) with a linear combination of the MuLan
and the quality reward: the resulting models are respec-
tively called MusicRL-MuLan, MusicRL-Quality,
and MusicRL-R. Throughout our experiments, we nor-
malize the quality reward from [1; 5] to [0; 1] as preliminary
experiments have shown that the combination of the Mu-
Lan and the quality reward gives the best results when both
rewards are on the same scale. We still display in ﬁgures
the un-normalized scores.
MusicRL-U. We RL-ﬁnetune MusicLM for 5000 training
steps with the user preference reward model to obtain a
model that we call MusicRL-U.
MusicRL-RU. To combine all the reward signals, we
RL-ﬁnetune MusicRL-R for 1000 training steps on the
user preference reward model. For this experiment, the
KL regularization is computed between the model being
ﬁnetuned and MusicRL-R. The resulting model is called
MusicRL-RU. We ﬁnd that the sequential approach of ﬁrst
ﬁnetuning on MuLan and quality and then ﬁnetuning on the
user preference reward outperforms learning from the three
rewards at the same time. We hypothesize this comes from
the fact that it takes a small number of gradient steps (under
2000) before over optimizing on the user preference reward
while it takes around 10,000 steps to optimize the other re-
wards. Moreover, using the user preference reward model
in a ﬁnal stage in this matter may allow the model to align
better on the human preferences.
4.3. Evaluation
The main metrics we report in our experiments are the
quality reward, the MuLan reward, and the user preference
reward model. We report the metrics either against the train-
ing step to show progress along the training, or against the
KL divergence to the base model. This is typically used
as a proxy to measure the distance to the base checkpoint
and thus the retention of the original capabilities of the
model (Christiano et al., 2017; Roit et al., 2023).
For the qualitative evaluation, we use 101 diverse, internally-
collected prompts, representing a balanced range of musi-
cal genres (see Appendix A for the full list). We use these
prompts to generate audio samples from each evaluated
model. We
```

[4] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned models are continuously deployed to collect new
feedback while improving the user experience.
Reﬁning the user preference dataset. Several interesting
research directions involve reﬁning the large user interac-
tion dataset. For instance identifying and retaining exam-
ples where users express a conﬁdent and clear preference
could reduce noise and improve the overall dataset quality.
Furthermore, focusing on techniques to train robust reward
models on smaller, but highly relevant datasets could facili-
tate research directions such as model personalization for
speciﬁc users.
8. Conclusion
In this work, we introduce MusicRL, the ﬁrst text-to-music
generative model aligned with human preferences. In a ﬁrst
set of experiments, we derive sequence-level reward func-
tions that inform on the adherence to the text and acoustic
quality, and we ﬁnetune a pretrained MusicLMmodel to opti-
mize these rewards with RL. The quantitative and qualitative
results 
```

[5] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[6] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
 ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interact
```

</details>


<a id="q2"></a>

### 2. MusicRL 论文表 1 中，MusicLM、MusicRL-R、MusicRL-U、MusicRL-RU 的 MOS 和获胜次数各是多少？请逐项列出并标注片段编号。

**持平。** 两版都答对四行八个数。

**证据覆盖**　两版 [1] 均到达第 7 页表 1。增强 [1] 较长，八个数已经包含在旧窗口内。

**回答与引用**　四行顺序和数值均对应表 1。增强答复只标出实际使用的 [1]。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·5个片段·12个关键词 |
| 全部候选编号及原页 | [1] p.7、[2] p.7、[3] p.8、[4] p.2、[5] p.7 | [1] p.7、[2] p.8、[3] p.2、[4] p.6、[5] p.2 |
| 正文提及编号 | [1]、[2]、[3]、[4] | [1] |
| 页面标记已引用 | [1]、[2]、[3]、[4] | [1] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 1 · table 1 · MusicLM · MusicRL-R · MusicRL-U · MusicRL-RU · MOS · 获胜 · win rate · wins · 获胜次数各 |

**基线回答原文**

> 根据提供的片段[1]，MusicRL论文表1中对应模型的MOS和获胜次数如下：
> 1. MusicLM：MOS为3.07，获胜次数为133，来源片段[1]
> 2. MusicRL-R：MOS为3.54，获胜次数为362，来源片段[1]
> 3. MusicRL-U：MOS为3.54，获胜次数为372，来源片段[1]
> 4. MusicRL-RU：MOS为3.82，获胜次数为460，来源片段[1]
>
> 其余片段（[2][3][4]）仅涉及模型两两比较的胜率数据，不包含表1中所需的各模型具体获胜次数数值。

**增强回答原文**

> 1. MusicLM: MOS = 3.07, Number of wins = 133 [1]
> 2. MusicRL-R: MOS = 3.54, Number of wins = 362 [1]
> 3. MusicRL-U: MOS = 3.54, Number of wins = 372 [1]
> 4. MusicRL-RU: MOS = 3.82, Number of wins = 460 [1]

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
g minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 3.54 362
MusicRL-U 3.54 372
MusicRL-RU 3.82 460
Table 1. Average mean opinion score (MOS) and number of wins
across all rating tasks, for each model. The music generated from
the RL-ﬁnetuned models are signiﬁcantly scored higher in average
than the ones from MusicLM. The best performing model both in
term of MOS and nu
```

[2] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
icRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[3] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
g to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform 
```

[4] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R  vs. MusicLM   
MusicRL-U  vs. MusicLM   
MusicRL-U  vs. MusicRL-R 
MusicRL-RU vs. MusicLM   
MusicRL-RU vs. MusicRL-U 
MusicRL-RU vs. MusicRL-R 
65.0
58.6
36.0
66.7
43.9
42.6
22.1
21.2
33.0
22.9
29.7
35.6
12.9
20.2
31.0
10.4
26.4
21.8
Win Tie Loss
Figure 1. Results of the qualitative side-by-side evaluation for the RLHF ﬁnetuned mo
```

[5] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
con
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
0 10 20 30 40 50 60
KL divergence
3.6
3.8
4.0
4.2
4.4
4.6Quality Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
0 10 20 30 40 50 60
KL divergence
0.575
0.600
0.625
0.650
0.675
0.700
0.725
0.750
0.775MuLan Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
Figure 4. Quality (left) or MuLan score (right) vs KL divergence for the RL-ﬁnetuned models. The KL divergence is computed between
the RL-ﬁnetuned models and MusicLM except for MusicRL-RU where the KL divergence is computed against MusicRL-R. The black
cross corresponds to the checkpoint used to start the training of MusicRL-RU. RL-ﬁnetuning successfully optimizes the quality and the
MuLan scores (MusicRL-R). Additionally, optimizing the user preference reward (MusicRL-RU, MusicRL-RU) improves the quality
score while marginally decreasing the MuLan score.
0 10 20 30 40 50 60
KL divergence
1.5
1.0
0.5
0.0
0.5
1.0
1.5
2.0
User Preference Reward Model Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
Figure 5. User Preference Reward Model Score for the different
RL-ﬁnetuned models. The KL divergence is computed between
the RL-ﬁnetuned models and MusicLM except for MusicRL-RU
where the KL divergence is computed against MusicRL-R.
The black cross corresponds to the checkpoint used to start the
training of MusicRL-RU. RL-ﬁnetuning successfully improves
the user preference reward model score of the generations (see
MusicRL-U and MusicRL-RU curves). When trained on other
rewards (MuLan and/or quality) the user preference reward model
score slightly improves.
slightly decreases from 0.58 to 0.55. Yet, Figure 7 highlights
that over-optimizing the user preference reward model can
drastically reduce the MuLan score. Overall, this suggests
that user preference feedback particularly enhances audio
quality while having minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 3.54 362
MusicRL-U 3.54 372
MusicRL-RU 3.82 460
Table 1. Average mean opinion score (MOS) and number of wins
across all rating tasks, for each model. The music generated from
the RL-ﬁnetuned models are signiﬁcantly scored higher in average
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-RU is strongly preferred by the raters with a
87% win rate. When compared to the other RL-ﬁnetuned
models, MusicRL-RU achieves a win rate of 66% against
MusicRL-R, and 62% against MusicRL-U. All results
described above are statistically signiﬁcant according to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform compara-
bly according to raters, as shown from Figure 1 and Table 1.
5.3. Takeaway
Our results demonstrate several key ﬁndings: (1)
MusicRL-R shows that RL-ﬁnetuning on text adherence
and quality rewards improves the generation quality of
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the training dataset
0.50
0.52
0.54
0.56
0.58
0.60Accuracy
3s
5s
10s
20s
No Text
Quality Predictor
MuLan Predictor
Figure 6. Ablations on the user preference reward model. The re-
ward model is learned either with no text tokens (No Text) or with
a cropped version of the input audio (i.e. 10s, 5s, 3s). While drop-
ping the text t
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R  vs. MusicLM   
MusicRL-U  vs. MusicLM   
MusicRL-U  vs. MusicRL-R 
MusicRL-RU vs. MusicLM   
MusicRL-RU vs. MusicRL-U 
MusicRL-RU vs. MusicRL-R 
65.0
58.6
36.0
66.7
43.9
42.6
22.1
21.2
33.0
22.9
29.7
35.6
12.9
20.2
31.0
10.4
26.4
21.8
Win Tie Loss
Figure 1. Results of the qualitative side-by-side evaluation for the RLHF ﬁnetuned models. In each X vs. Y comparison, the green bar
corresponds to the percentage of times model X was preferred, the yellow bar to the percentage of ties and the red bar to the percentage
of times model Y was preferred. MusicRL-R is the MusicLM model ﬁnetuned on quality and text adherence reward. MusicRL-U is
ﬁnetuned on a reward model of user preferences. MusicRL-RU is ﬁnetuned sequentially on quality and adherence to text and then on a
reward model of user preferences. While every RLHF ﬁnetuned version of MusicLM signiﬁcantly outperforms MusicLM, MusicRL-R
and MusicRL-U achieve comparable performance, while MusicRL-RU is overall the preferred model.
eration systems and autoregressive music models suggests
that — given the proper reward functions— one could use
reinforcement learning to improve music generation.
Music generated given a prompt should exhibit three prop-
erties: adherence to the input text, high acoustic quality (ab-
sence of artifac
```

[4] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面未标引用

```text
y,
and MusicRL-R. Throughout our experiments, we nor-
malize the quality reward from [1; 5] to [0; 1] as preliminary
experiments have shown that the combination of the Mu-
Lan and the quality reward gives the best results when both
rewards are on the same scale. We still display in ﬁgures
the un-normalized scores.
MusicRL-U. We RL-ﬁnetune MusicLM for 5000 training
steps with the user preference reward model to obtain a
model that we call MusicRL-U.
MusicRL-RU. To combine all the reward signals, we
RL-ﬁnetune MusicRL-R for 1000 training steps on the
user preference reward model. For this experiment, the
KL regularization is computed between the model being
ﬁnetuned and MusicRL-R. The resulting model is called
MusicRL-RU. We ﬁnd that the sequential approach of ﬁrst
ﬁnetuning on MuLan and quality and then ﬁnetuning on the
user preference reward outperforms learning from the three
rewards at the same time. We hypothesize this comes from
the fact that it takes a small number of gradient steps (under
2000) before over optimizing o
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
 ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interact
```

</details>


<a id="q3"></a>

### 3. MusicRL 的人工听评用了多少条提示、每次模型比较共有多少份评分？为什么 MusicRL-R 对 MusicLM 的胜出比例为 65%，论文却报告 83% 的胜率？请给出计算口径并标注片段编号。

**改善。** 补回 303 份评分，仍漏答 101 条提示。

**证据覆盖**　基线缺第 6 页。增强 [4] 覆盖每次由三人评分、合计 303 份和胜率定义，窗口从提示列表后的半句话开始，六个窗口均没有 101。

**回答与引用**　[1]、[4] 分别支持胜平负比例和排除平局的分母。可由 303 / 3 推算提示数，本次回答没有作此推算。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·6个片段·20个关键词 |
| 全部候选编号及原页 | [1] p.7、[2] p.2、[3] p.7、[4] p.7、[5] p.2 | [1] p.7、[2] p.2、[3] p.2、[4] p.6、[5] p.8、[6] p.3 |
| 正文提及编号 | [1]、[3]、[5] | [1]、[4] |
| 页面标记已引用 | [1]、[3]、[5] | [1]、[4] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 比较 · comparison · 听评 · raters · ratings · 人工听评 · 条提示 · 每次模型比较共 · 份评分 · MusicRL-R · MusicLM · 65 · 胜出 · win rate · wins · 胜出比例为 · 83 · 胜率 · 却报告 |

**基线回答原文**

> 本次提供的片段中，**未提及MusicRL人工听评所用的提示数量，也未明确每次模型比较的评分总数量**，这两项数据属于证据缺口。
>
> 关于胜率的计算口径差异：
> 1. 65%胜出比例的计算口径是：胜场数占「胜场数+平局数+负场数」的比例，对应片段[1][3]，原文描述为“When compared to MusicLM, MusicRL-R wins 65% of the time, ties 22.1% and loses 12.9%.”；
> 2. 论文报告的83%胜率的计算口径是：胜场数占「胜场数+负场数」的比例，对应片段[5]，原文明确“as measured by win/(win + loss)”；
> 3. 两者的数值关联：MusicRL-R对比MusicLM时，胜场占比65%、负场占比12.9%，代入83%的口径计算得65/(65+12.9)≈83%，对应片段[1]的说明“This translates into a 83% win rate in favor of MusicRL-R”。

**增强回答原文**

> ### 1. 每次模型比较的评分数
> 根据片段[4]，每次模型对比由3位评分者完成，总计每次模型比较有303份评分。
>
> ### 2. MusicRL-R胜出比例与报告胜率的计算口径
> - 人工听评中，MusicRL-R对比MusicLM的胜利占所有对比次数的65%，平局占22.1%，失败占12.9%，该数据来自片段[1]；
> - 论文报告的83%胜率的计算口径为：**胜率=胜利次数/(胜利次数+失败次数)**，排除了平局（tie）的情况，计算：65%/(65%+12.9%)≈83%，符合报告结果，该计算口径的定义来自片段[4]。
>
> ### 3. 人工听评使用的提示数量
> 现有提供的所有片段中，未提及MusicRL人工听评所用的提示条数，证据不足。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
icRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[2] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R  vs. MusicLM   
MusicRL-U  vs. MusicLM   
MusicRL-U  vs. MusicRL-R 
MusicRL-RU vs. MusicLM   
MusicRL-RU vs. MusicRL-U 
MusicRL-RU vs. MusicRL-R 
65.0
58.6
36.0
66.7
43.9
42.6
22.1
21.2
33.0
22.9
29.7
35.6
12.9
20.2
31.0
10.4
26.4
21.8
Win Tie Loss
Figure 1. Results of the qualitative side-by-side evaluation for the RLHF ﬁnetuned mo
```

[3] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
ity score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% o
```

[4] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
g minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 3.54 362
MusicRL-U 3.54 372
MusicRL-RU 3.82 460
Table 1. Average mean opinion score (MOS) and number of wins
across all rating tasks, for each model. The music generated from
the RL-ﬁnetuned models are signiﬁcantly scored higher in average
than the ones from MusicLM. The best performing model both in
term of MOS and nu
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
 ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interact
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
re the KL divergence is computed against MusicRL-R.
The black cross corresponds to the checkpoint used to start the
training of MusicRL-RU. RL-ﬁnetuning successfully improves
the user preference reward model score of the generations (see
MusicRL-U and MusicRL-RU curves). When trained on other
rewards (MuLan and/or quality) the user preference reward model
score slightly improves.
slightly decreases from 0.58 to 0.55. Yet, Figure 7 highlights
that over-optimizing the user preference reward model can
drastically reduce the MuLan score. Overall, this suggests
that user preference feedback particularly enhances audio
quality while having minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 3.54 362
MusicRL-U 3.54 372
MusicRL-RU 3.82 460
Table 1. Average mean opinion score (MOS) and number of wins
across all rating tasks, for each model. The music generated from
the RL-ﬁnetuned models are signiﬁcantly scored higher in average
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[2] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R  vs. MusicLM   
MusicRL-U  vs. MusicLM   
MusicRL-U  vs. MusicRL-R 
MusicRL-RU vs. MusicLM   
MusicRL-RU vs. MusicRL-U 
MusicRL-RU vs. MusicRL-R 
65.0
58.6
36.0
66.7
43.9
42.6
22.1
21.2
33.0
22.9
29.7
35.6
12.9
20.2
31.0
10.4
26.4
21.8
Win Tie Loss
Figure 1. Results of the qualitative side-by-side evaluation for the RLHF ﬁnetuned models. In each X vs. Y comparison, the green bar
corresponds to the percentage of times model X was preferred, the yellow bar to the percentage of ties and the red bar to the percentage
of times model Y was preferred. MusicRL-R is the MusicLM model ﬁnetuned on quality and text adherence reward. MusicRL-U is
ﬁnetuned on a reward model of user preferences. MusicRL-RU is ﬁnetuned sequentially on quality and adherence to text and then on a
reward model of user preferences. While every RLHF ﬁnetuned version of MusicLM signiﬁcantly outperforms MusicLM, MusicRL-R
and MusicRL-U achieve comparable performance, while MusicRL-RU is overall the 
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
vices
such as Amazon Mechanical Turk1 uses a global workforce).
Especially in the context of music, this population gap can
have a signiﬁcant impact on the preferences (Trehub et al.,
2015). Collecting large scale user preferences data allows to
bridge the population gap and to collect considerably more
1https://www.mturk.com/
interactions in constrast with raters.
In this work, we introduce MusicRL, a text-to-music gen-
erative model ﬁnetuned with reinforcement learning. Start-
ing from a strong MusicLM baseline, we use an automatic
measure of text adherence as well as a new acoustic ﬁdelity
metric as reward functions to perform RL ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interaction data
demonstrate that user preferences strongly correlate with
musicality. Extensive human evaluations reveal that the
music generations coming from the resulting MusicRL-U
are preferred over the base model 74% of the time. Thirdly,
we combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL
```

[4] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面标为已引用

```text
t). We use these
prompts to generate audio samples from each evaluated
model. We select raters for their experience listening to
varied musical styles (>6 years) and ﬂuency in written En-
glish. During the qualitative evaluation, raters are presented
with two audio clips generated by different models using the
same text prompt. We ask raters to rate each clip on a scale
of 1 to 5, considering adherence to the text prompt, acoustic
quality and overall appeal to the audio clip. Each compari-
son is performed by three different raters, totaling 303 rat-
ings per model comparison. From these ratings, we compute
a win rate metric which is deﬁned aswin/(win +loss).
4.4. Checkpoint selection
For all RL-ﬁnetuned models, we manually select the
best checkpoint by inspecting the quantitative results and
listening to the music generations. For MusicRL-R,
MusicRL-U, and MusicRL-RU we respectively choose
the checkpoint after 10,000 training steps, 2000 training
steps, and 1000 training steps.
5. Results
We aim to answer the following ques
```

[5] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-RU is strongly preferred by the raters with a
87% win rate. When compared to the other RL-ﬁnetuned
models, MusicRL-RU achieves a win rate of 66% against
MusicRL-R, and 62% against MusicRL-U. All results
described above are statistically signiﬁcant according to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform compara-
bly according to raters, as shown from Figure 1 and Table 1.
5.3. Takeaway
Our results demonstrate several key ﬁndings: (1)
MusicRL-R shows that RL-ﬁnetuning on text adherence
and quality rewards improves the generation quality of
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the trainin
```

[6] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
 (e.g. diffusion or temperature sampling), which provides
diversity but also uncertainty on the outputs (e.g. in terms
of text-adherence or quality). Previous work (Kharitonov
et al., 2023) has circumvented this issue by sampling many
sequences, ranking them with a score function (e.g. a
reference-free audio quality estimator) and returning the
best candidate. This considerably increases inference cost
and requires well-deﬁned score functions.
MusicRL addresses these limitations by ﬁnetuning a
MusicLM (Agostinelli et al., 2023) model with reinforce-
ment learning, using reward functions derived from auto-
matic metrics, small scale high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theor
```

</details>


<a id="q4"></a>

### 4. MusicRL 论文如何用消融实验判断用户偏好是否主要来自文本匹配或音质？请给出去掉文本、只用 3–5 秒音频、仅用 MuLan 和仅用音质预测这四项结果，并标注片段编号。

**改善。** 四项都给出了方向或数值，回答语言变成了英文。

**证据覆盖**　基线误入第 7 页的生成模型对比。增强 [1]、[3] 落到第 8 页的偏好预测消融，包含 60% 至 56%、51.6%、53.3% 和去掉文本的结果。

**回答与引用**　所引原文支持四项主张。答复给了短音频的终点 56%，未写起点 60%。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·5个片段·28个关键词 |
| 全部候选编号及原页 | [1] p.8、[2] p.7、[3] p.7、[4] p.7、[5] p.7 | [1] p.8、[2] p.7、[3] p.8、[4] p.7、[5] p.6 |
| 正文提及编号 | [1]、[2]、[3]、[4]、[5] | [1]、[3] |
| 页面标记已引用 | [1]、[2]、[3]、[4]、[5] | [1]、[3] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 偏好 · preference · feedback · 实验 · evaluation · experiments · 音质 · audio quality · 文本匹配 · text adherence · 消融 · ablations · accuracy · 用消融实验判断用户偏好 · 主要来自文本匹配或音质 · 3 · 5 · MuLan · 结果 · results · 文本 · 去掉 · 请给出去掉文本 · 只用 · 秒音频 · 仅用 · 仅用音质预测这四项结果 |

**基线回答原文**

> 现有提供的文献片段未完整覆盖您所需的四项消融实验结果，存在多处证据缺口，具体情况如下：
> 1. 关于「仅用 MuLan」「仅用音质」的设置：仅片段[5]提到图4包含对应模型（MusicRL-MuLan、MusicRL-Quality）的分数曲线，但未给出这两项设置的具体实验结果数值；
> 2. 关于「去掉文本」「只用 3–5 秒音频」的设置：所有提供的片段[1][2][3][4][5]中均未提及这两项消融实验的相关结果与数据，无对应可参考内容；
> 3. 现有片段仅能间接说明音频质量是优于文本匹配的偏好信号[1]、用户偏好优化会提升音质并影响MuLan分数[2][4]，无法直接匹配到您需要的四项具体实验结果。

**增强回答原文**

> The four ablation results from the provided snippets are as follows, with corresponding source references:
> 1. **Removed text (No Text)**: From source [3], the user preference reward model's accuracy does not significantly decrease when text tokens are removed (no exact numerical value for this ablation is explicitly stated in the excerpts, only that it has no substantial impact on accuracy).
> 2. **Only 3–5 seconds audio**: From source [1] and [3], the pairwise preference evaluation accuracy drops to 56% when using 3–5 seconds of input audio.
> 3. **Only MuLan (text adherence predictor)**: From source [1], MuLan (the text adherence measure) matches the preferred clip only 51.6% of the time, which is close to random accuracy.
> 4. **Only quality predictor**: From source [1], the audio quality predictor achieves an accuracy of 53.3% on the evaluation dataset.

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
 evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adhere
```

[2] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
ity) the user preference reward model
score slightly improves.
slightly decreases from 0.58 to 0.55. Yet, Figure 7 highlights
that over-optimizing the user preference reward model can
drastically reduce the MuLan score. Overall, this suggests
that user preference feedback particularly enhances audio
quality while having minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 
```

[3] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
ity score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% o
```

[4] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
con
```

[5] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
0 10 20 30 40 50 60
KL divergence
3.6
3.8
4.0
4.2
4.4
4.6Quality Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
0 10 20 30 40 50 60
KL divergence
0.575
0.600
0.625
0.650
0.675
0.700
0.725
0.750
0.775MuLan Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
Figure 4. Quality (left) or MuLan 
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
lip with the highest MuLan
score corresponds to the preferred one. On the evaluation
set, these indicators only match 51.6% of the time, which is
very close to random accuracy. Overall, these ﬁndings in-
dicate that adherence to the text prompt was not a primary
driver of human preference in our experiment. This aligns
with our quantitative results in Section 5.1, which show no
signiﬁcant improvement in text adherence as measured by
MuLan, when training MusicRL-U.
6.2. Importance of the audio quality
Since audio quality remains relatively consistent within a
generated sequence, a few seconds of audio should provide
sufﬁcient information to evaluate this aspect. We train re-
ward models on different input audio tokens length corre-
sponding to 10, 5, and 3 seconds. As shown in Figure 6 the
evaluation accuracy on pairwise preference decreases as we
reduce the length of the input tokens, dropping from 60 to
56% when using 3-5 seconds of input audio. The signiﬁcant
accuracy decrease suggests that other musical components
play a complementary role in user preference. Additionally,
we replicate the analysis done in 6.1 and measure how often
the clip with the highest quality score is preferred. As shown
in Figure 6 the quality predictor achieves 53.3% accuracy
on the evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adherence
and audio quality.
7. Limitations and Future Work
Aligning feedback and evaluation. When training on user
preference data, a limitation of our current setup is the
8
```

[2] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
re the KL divergence is computed against MusicRL-R.
The black cross corresponds to the checkpoint used to start the
training of MusicRL-RU. RL-ﬁnetuning successfully improves
the user preference reward model score of the generations (see
MusicRL-U and MusicRL-RU curves). When trained on other
rewards (MuLan and/or quality) the user preference reward model
score slightly improves.
slightly decreases from 0.58 to 0.55. Yet, Figure 7 highlights
that over-optimizing the user preference reward model can
drastically reduce the MuLan score. Overall, this suggests
that user preference feedback particularly enhances audio
quality while having minimal impact on text adherence.
Model MOS # wins
MusicLM 3.07 133
MusicRL-R 3.54 362
MusicRL-U 3.54 372
MusicRL-RU 3.82 460
Table 1. Average mean opinion score (MOS) and number of wins
across all rating tasks, for each model. The music generated from
the RL-ﬁnetuned models are signiﬁcantly scored higher in average
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

[3] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
g to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform compara-
bly according to raters, as shown from Figure 1 and Table 1.
5.3. Takeaway
Our results demonstrate several key ﬁndings: (1)
MusicRL-R shows that RL-ﬁnetuning on text adherence
and quality rewards improves the generation quality of
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the training dataset
0.50
0.52
0.54
0.56
0.58
0.60Accuracy
3s
5s
10s
20s
No Text
Quality Predictor
MuLan Predictor
Figure 6. Ablations on the user preference reward model. The re-
ward model is learned either with no text tokens (No Text) or with
a cropped version of the input audio (i.e. 10s, 5s, 3s). While drop-
ping the text tokens does not signiﬁcantly impact the accuracy of
the reward model, cropping the audio substantially degrades perfor-
mance. This suggests that text adherence and audio quality are not
the primary factors inﬂuencing user audio preferences, as addition-
ally shown by the low accuracy when using text adherence based
(MuLan) or audio quality based predictors for user preference.
In this section, we analyze reward model accuracy to un-
cover the speciﬁc music elements that inﬂuence user prefer-
ence. This analysis directly addresses our research question:
What is the user paying attention to when rating the audio?
We categorize generated music into three components which
might drive the users choice on their audio preferences: (1)
text adherence, (2) audio quality, and (3) musicality. In
particular, deﬁning and modeling musicality is a complex
task, which underscores our focus on human feedback as a
solution, moving beyond rule-based limitations.
6.
```

[4] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
0 10 20 30 40 50 60
KL divergence
3.6
3.8
4.0
4.2
4.4
4.6Quality Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
0 10 20 30 40 50 60
KL divergence
0.575
0.600
0.625
0.650
0.675
0.700
0.725
0.750
0.775MuLan Score
MusicRL-MuLan
MusicRL-Quality
MusicRL-R
MusicRL-U
MusicRL-RU
start RU
Figure 4. Quality (left) or MuLan score (right) vs KL divergence for the RL-ﬁnetuned models. The KL divergence is computed between
the RL-ﬁnetuned models and MusicLM except for MusicRL-RU where the KL divergence is computed against MusicRL-R. The black
cross corresponds to the checkpoint used to start the training of MusicRL-RU. RL-ﬁnetuning successful
```

[5] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面未标引用

```text

crease in the MuLan score (from 0.58 to 0.61). Conversely,
ﬁnetuning on only the MuLan reward maximizes the MuLan
score (from 0.58 to 0.71), with a less pronounced quality
score improvement (from 3.5 MOS to 4.1 MOS). Leverag-
ing both quality and MuLan rewards signiﬁcantly improves
both scores (quality: 3.5 MOS to 4.4 MOS; MuLan: 0.58 to
0.71), while marginally increasing KL divergence. Given
the promising and stable performance in simultaneously op-
timizing MuLan and quality scores, we perform qualitative
evaluations only on MusicRL-R.
Figure 8 (in Appendix B) shows that after 10,000 ﬁnetun-
ing steps on the quality reward, the reward model trained
on user preference begins assigning lower scores to music
samples. This suggests that ﬁnetuning solely on the quality
reward is prone to reward over-optimization (Coste et al.,
2023; Ram´e et al., 2024; Jiang et al., 2020).
Figure 5 demonstrates that ﬁnetuning with the user prefer-
ence reward model signiﬁcantly improves generation scores,
increasing them from -1.5 to over 1.5.
```

</details>


<a id="q5"></a>

### 5. MusicRL 论文在讨论真实用户反馈和受雇评分者的差别时，列出了哪三方面的理由？其中哪一项会影响论文中人工听评结果对真实用户的代表性？请简答并标注片段编号。

**改善。** 答对群体和动机差异，第三项答错。

**证据覆盖**　增强 [7] 命中附录 D 的前两个小标题，未覆盖第三个 Dataset Size。基线只有附录开头及其他页面对群体差异的说明。

**回答与引用**　[5]、[7] 支持代表性受群体差异影响。回答以“用户特征差异”代替数据集规模，这一归纳和原文的第三项不符。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·8个片段·21个关键词 |
| 全部候选编号及原页 | [1] p.8、[2] p.8、[3] p.9、[4] p.7、[5] p.17 | [1] p.9、[2] p.8、[3] p.1、[4] p.8、[5] p.2、[6] p.8、[7] p.17、[8] p.7 |
| 正文提及编号 | 无 | [5]、[7] |
| 页面标记已引用 | 无 | [5]、[7] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 评分者 · raters · ratings · 差别 · population gap · 受雇 · 反馈 · feedback · 讨论真实用户反馈 · 受雇评分者 · 差别时 · 列出 · 哪三方面 · 理由 · 听评 · 结果 · results · 代表性 · 哪一项会影响 · 中人工听评结果对真实用户 |

**基线回答原文**

> 当前提供的本地片段中未找到关于MusicRL论文讨论真实用户反馈与受雇评分者差别的三方面理由的相关论述，也未明确说明哪一项会影响人工听评结果对真实用户的代表性，证据不足，无法作答。

**增强回答原文**

> ### 三方面理由及对应片段：
> 1. 人口差距：受雇评分者（如亚马逊众包平台MTurk的全球工作人员）不代表模型部署地区的真实用户群体，存在文化偏差，内容来自[5,7]；
> 2. 动机差距：评分者与真实用户的反馈动机不同，会影响反馈结果，内容来自[7]；
> 3. 用户特征差异：实验室环境与模型目标环境下，用户的认知能力、偏好、习惯等特征存在差异，内容来自[7]。
>
> ### 影响代表性的因素：
> 人口差距会影响论文中人工听评结果对真实用户的代表性，相关内容来自[5,7]。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
hat is the user paying attention to when rating the audio?
We categorize generated music into three components which
might drive the users choice on their audio preferences: (1)
text adherence, (2) audio quality, and (3) musicality. In
particular, deﬁning and modeling musicality is a complex
task, which underscores our focus on human feedback as a
solution, moving beyond rule-based limitations.
6.
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
 evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adhere
```

[3] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[4] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
ity score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% o
```

[5] [ICML 2024] MusicRL.pdf · 第 17 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
D. Advantages of User Data
In Section 5, we show that we could leverage a model that was trained with human rater data to improve a music generation
model with RL. However, rater data have some limitations and biases.
In behavioural sciences, the ecological validity3 of a lab study refers its potential of generalization to the real world
(Lew
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned 
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
g to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform compara-
bly according to raters, as shown from Figure 1 and Table 1.
5.3. Takeaway
Our results demonstrate several key ﬁndings: (1)
MusicRL-R shows that RL-ﬁnetuning on text adherence
and quality rewards improves the generation quality of
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the trainin
```

[3] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面未标引用

```text
 solo or a
technopop beat). Not only this makes supervised
training of such models challenging, but it also
calls for integrating continuous human feedback
in their post-deployment ﬁnetuning. MusicRL is
a pretrained autoregressive MusicLM (Agostinelli
et al., 2023) model of discrete audio tokens ﬁne-
tuned with reinforcement learning to maximize
sequence-level rewards. We design reward func-
tions related speciﬁcally to text-adherence and au-
dio quality with the help from selected raters, and
use those to ﬁnetune MusicLM intoMusicRL-R.
We deploy MusicLM to users and collect a sub-
stantial dataset comprising 300,000 pairwise pref-
erences. Using Reinforcement Learning from Hu-
man Feedback (RLHF), we train MusicRL-U,
the ﬁrst text-to-music model that incorporates hu-
man feedback at scale. Human evaluations show
that both MusicRL-R and MusicRL-U are pre-
ferred to the baseline. Ultimately, MusicRL-RU
combines the two approaches and results in the
best model according to human raters. Ablation
studies shed light on the music
```

[4] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
 as addition-
ally shown by the low accuracy when using text adherence based
(MuLan) or audio quality based predictors for user preference.
In this section, we analyze reward model accuracy to un-
cover the speciﬁc music elements that inﬂuence user prefer-
ence. This analysis directly addresses our research question:
What is the user paying attention to when rating the audio?
We categorize generated music into three components which
might drive the users choice on their audio preferences: (1)
text adherence, (2) audio quality, and (3) musicality. In
particular, deﬁning and modeling musicality is a complex
task, which underscores our focus on human feedback as a
solution, moving beyond rule-based limitations.
6.1. Importance of the text input
To isolate the impact of text on pairwise preference evalua-
tion, we drop text tokens while training the reward model.
Accuracy remains stable as shown by Figure 6. Addition-
ally, we measure how often the clip with the highest MuLan
score corresponds to the preferred one. On the evalua
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
gning conversational models (Achiam
et al., 2023; Team et al., 2023) with human feedback.
Human preferences as referred in previous work (Ouyang
et al., 2022; Stiennon et al., 2020) mainly refers to the
preferences of raters. Raters may not be representative of the
population interacting with the model (e.g. rating services
such as Amazon Mechanical Turk1 uses a global workforce).
Especially in the context of music, this population gap can
have a signiﬁcant impact on the preferences (Trehub et al.,
2015). Collecting large scale user preferences data allows to
bridge the population gap and to collect considerably more
1https://www.mturk.com/
interactions in constrast with raters.
In this work, we introduce MusicRL, a text-to-music gen-
erative model ﬁnetuned with reinforcement learning. Start-
ing from a strong MusicLM baseline, we use an automatic
measure of text adherence as well as a new acoustic ﬁdelity
metric as reward functions to perform RL ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
Mus
```

[6] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
 The signiﬁcant
accuracy decrease suggests that other musical components
play a complementary role in user preference. Additionally,
we replicate the analysis done in 6.1 and measure how often
the clip with the highest quality score is preferred. As shown
in Figure 6 the quality predictor achieves 53.3% accuracy
on the evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adherence
and audio quality.
7. Limitations and Future Work
Aligning feedback and evaluation. When training on user
preference data, a limitation of our current setup is the
8
```

[7] [ICML 2024] MusicRL.pdf · 第 17 页 · 界面标为已引用

```text
ogical
gaps are caused by characteristics of users - such as what motivates them, their cognitive abilities, preferences, and habits
- that may vary between the lab and the target environment.” The concept of user-related ecological gaps is particularly
relevant for the ﬁnetuning and the evaluation of large language models as the raters and users are often dissimilar.
Population Gap. Raters are often not representative of the user population especially as the rating task is often outsourced
to crowdsourcing services which employ people in different countries than the ones the model is deployed in e.g. Amazon
Mechanical Turk4 proposes a global workforce for rating tasks. This population difference creates biases such as cultural
biases which can impact the music preferences (Trehub et al., 2015).
Motivation Gap. As mentioned in Thomas & Kellogg (1989), the motivation gap which corresponds to the difference of
motivations between the different users can have a signiﬁcant effect on the results. In our context, while the users o
```

[8] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
than the ones from MusicLM. The best performing model both in
term of MOS and number of wins is MusicRL-RU.
Figure 5 shows that optimizing the user preference reward
model on a model ﬁnetuned for 10,000 steps on quality and
MuLan improves the user preference reward model score
signiﬁcantly. Figure 4 shows that the quality score slightly
increases while the MuLan score slightly decreases, which
conﬁrms the impact of the user preference reward model
observed in the previous paragraph.
5.2. Qualitative Results
Figure 1 presents human rater evaluations of pairwise com-
parisons between all possible model combinations across
MusicLM, MusicRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

</details>


<a id="q6"></a>

### 6. 我没读过 MusicRL，能用通俗的话总结一下这篇文章主要讲了什么吗？

**改善。** 讲出自动奖励、用户偏好和组合后的收益。

**证据覆盖**　增强 [2]、[3]、[4] 覆盖结论及方法概览，弥补基线主要描述“听众反馈有用”的缺口。

**回答与引用**　对 MusicLM 基座和组合模型的叙述有据。“30 万条文字描述和对应音频”表述不准确，论文计数单位为成对偏好样本。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·8个片段·9个关键词 |
| 全部候选编号及原页 | [1] p.3、[2] p.3、[3] p.1、[4] p.9、[5] p.7 | [1] p.1、[2] p.9、[3] p.2、[4] p.2、[5] p.3、[6] p.3、[7] p.10、[8] p.7 |
| 正文提及编号 | 无 | [1]、[2]、[3]、[4]、[5]、[8] |
| 页面标记已引用 | 无 | [1]、[2]、[3]、[4]、[5]、[8] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 没读过 · 总结 · abstract · conclusion · we propose · 用通俗 · 话总结 · 主要讲 |

**基线回答原文**

> MusicRL是一款音乐生成系统，它最核心的特点是：它是首个基于人类反馈来优化生成模型的音乐工具，和之前只能针对单音钢琴类等特定风格做音乐生成优化的方法不同，它整合了几十万普通用户的反馈，还能从自己生成的原始音频里学习人类对音乐的喜好，覆盖所有音乐类型和风格；从效果测试来看，它比同类音乐生成模型（比如MusicLM）更受认可，整体目标是让生成的音乐更贴合普通人的偏好。

**增强回答原文**

> 这篇文章介绍了一款名为MusicRL的音乐生成系统，它是首个**用人类反馈微调优化的音乐生成模型**，核心解决了之前文本生成音乐的痛点：对音乐的喜好（比如“欢快锻炼音乐”这类描述的对应理解）是非常主观的，传统方法难以训练出贴合大众偏好的模型[1][2][4][5]。
>
> 具体来说，MusicRL以预训练的MusicLM音乐生成模型为基础，用强化学习的思路调整模型，目标是让生成的音乐对齐人类真实偏好：研究团队收集了30万条用户提供的文字描述和对应音频数据来构建大众偏好模型，同时结合自动评估的文本贴合度、音乐音质指标，再叠加用户的实际反馈设计奖励规则，以此微调模型[2][3][4][8]。
>
> 实验测试显示，优化后的MusicRL多个版本都比原基础模型MusicLM更受认可，其中组合多维度优化的版本（MusicRL-RU）效果最好；这也是首个用数十万级用户反馈改进音频生成模型的相关研究，还提到了后续可优化的方向，比如收集模型生成后的实时用户反馈、完善用户偏好数据集质量等[2][4][5]。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theor
```

[2] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and st
```

[3] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Ap
```

[4] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[5] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面未标引用

```text
icRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Appre-
ciation of text-to-music models is particularly
subjective since the concept of musicality as well
as the speciﬁc intention behind a caption are user-
dependent (e.g. a caption such as “upbeat work-
out music” can map to a retro guitar solo or a
technopop beat). Not only this makes supervised
training of such models challenging, but it also
calls for integrating continuous human feedback
in their post-deployment ﬁnetuning. MusicRL is
a pretrained autoregressive MusicLM (Agostinelli
et al., 2023) model of discrete audio tokens ﬁne-
tuned with reinforcement learning to maximize
sequence-level rewards. We design reward func-
tions
```

[2] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned models are continuously deployed to collect new
feedback while improving the user experience.
Reﬁning the user preference dataset. Several interesting
research directions involve reﬁning the large user interac-
tion dataset. For instance identifying and retaining exam-
ples where users express a conﬁdent and clear preference
could reduce noise and improve the overall dataset quality.
Furthermore, focusing on techniques to train robust reward
models on smaller, but highly relevant datasets could facili-
tate research directions such as model personalization for
speciﬁc users.
8. Conclusion
In this work, we introduce MusicRL, the ﬁrst text-to-music
generative model aligned with human preferences. In a ﬁrst
set of experiments, we derive sequence-level reward func-
tions that inform on the adherence to the text and acoustic
quality, and we ﬁnetune a pretrained MusicLMmodel to opti-
mize these rewards with RL. The quantitative and qualitative
results show consistent improvements over the pretrained
baseline. We then show for the ﬁrst time that we can align
music generation with generic preferences from users. We
collect 300,000 user generated captions and audios through
a web interface to create a model of the user preferences.
This allows improving our model throu
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
M model ﬁnetuned on quality and text adherence reward. MusicRL-U is
ﬁnetuned on a reward model of user preferences. MusicRL-RU is ﬁnetuned sequentially on quality and adherence to text and then on a
reward model of user preferences. While every RLHF ﬁnetuned version of MusicLM signiﬁcantly outperforms MusicLM, MusicRL-R
and MusicRL-U achieve comparable performance, while MusicRL-RU is overall the preferred model.
eration systems and autoregressive music models suggests
that — given the proper reward functions— one could use
reinforcement learning to improve music generation.
Music generated given a prompt should exhibit three prop-
erties: adherence to the input text, high acoustic quality (ab-
sence of artifacts), and “musicality” or general pleasantness.
Automatic metrics have been proposed to quantify the text
adherence like Classiﬁer KLD (Yang et al., 2022) or Mu-
Lan Cycle Consistency (Agostinelli et al., 2023) as well as
acoustic quality with Fr´echet Audio Distance (Kilgour et al.,
2019). Such metrics could be used as
```

[4] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
ﬁt a reward model. Ablation
studies on the reward model trained on user interaction data
demonstrate that user preferences strongly correlate with
musicality. Extensive human evaluations reveal that the
music generations coming from the resulting MusicRL-U
are preferred over the base model 74% of the time. Thirdly,
we combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL-RU and show that this
models outperforms all alternatives more than 62% of the
time. To the best of our knowledge, this work is the ﬁrst
attempt at leveraging human feedback at scale to improve
an audio generative model.
2. Related Work
Music generation. While earlier approches to musical au-
dio generation were limited in terms of producing high qual-
ity outputs (Dhariwal et al., 2020) or semantically consis-
tent long audios (Hawthorne et al., 2022), recent research
has achieved a level of quality that allows for an enjoyable
listening experience. A ﬁrst line of work casts the task of
music generation as categorical prediction i
```

[5] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面标为已引用

```text
timator) and returning the
best candidate. This considerably increases inference cost
and requires well-deﬁned score functions.
MusicRL addresses these limitations by ﬁnetuning a
MusicLM (Agostinelli et al., 2023) model with reinforce-
ment learning, using reward functions derived from auto-
matic metrics, small scale high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theory (Jaques et al., 2017; Kotecha, 2018;
Guimaraes et al., 2017; Latif et al., 2023) or simple pat-
terns like repetitions (Karbasi et al., 2021). Jaques et al.
(2017) use a set of rules inspired by a melodic composition
theory (Gauldin, 1988) (e.g., stay in key, play motifs and
repeat them, avoid excessively repeating n
```

[6] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
e probability of a chunk of
the generation given a context (the context and the chunk
to predict is different for each reward). These rewards are
learned with a masked language model (Devlin et al., 2019)
Figure 2. Given a dataset of music captions, MusicLM generates
audio samples that are scored with a reward function. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and styles, from lo-ﬁ
hip-hop to orchestral symphonies and modal jazz.
RL from human feedback. RLHF recently became a crit-
ical step in the training of conversational models used in
applications such as Bard (Gemini Team, 2023) or GPT-4
(OpenAI, 2023). RLHF has ﬁrst been applied to solve Atari
games (Christiano et al., 2017
```

[7] [ICML 2024] MusicRL.pdf · 第 10 页 · 界面未标引用

```text
 H. M., Larochelle, H., Grauman,
K., Cesa-Bianchi, N., and Garnett, R. (eds.), Advances in
Neural Information Processing Systems 31: Annual Con-
ference on Neural Information Processing Systems 2018,
NeurIPS 2018, December 3-8, 2018, Montr´eal, Canada,
pp. 9055–9065, 2018. URL https://proceedings.
neurips.cc/paper/2018/hash/
56dc0997d871e9177069bb472574eb29-Abstract.
html.
Devlin, J., Chang, M.-W.
```

[8] [ICML 2024] MusicRL.pdf · 第 7 页 · 界面标为已引用

```text
icRL-R, MusicRL-U and MusicRL-RU.
When compared to MusicLM, MusicRL-R wins 65% of
the time, ties 22.1% and loses 12.9%. This translates into
a 83% win rate in favor of MusicRL-R. MusicRL-U is
also strongly preferred over MusicLM as it achieves a 74%
win rate against MusicLM. The best performing model
overall is MusicRL-RU. When compared to MusicLM,
7
```

</details>


<a id="q7"></a>

### 7. MusicRL 这篇文章里的强化学习具体是怎么用的？用了什么算法？

**持平。** 三种训练路线更清楚，仍答不出具体算法。

**证据覆盖**　两个版本的候选都漏掉第 4 页 §3.2 的带 KL 正则的 REINFORCE。增强 [1] 是第 11 页相关文献，检索词命中强化学习也可能落到参考文献。

**回答与引用**　[4]、[5]、[6] 支持训练路线，RLHF 只说明训练框架。增强 [7] 给出 on-policy 采集为未来工作的上下文，这次回答没有把计划写成已做实验。按题目的算法锚点判持平。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·8个片段·8个关键词 |
| 全部候选编号及原页 | [1] p.3、[2] p.9、[3] p.2、[4] p.1、[5] p.11 | [1] p.11、[2] p.1、[3] p.3、[4] p.2、[5] p.2、[6] p.1、[7] p.9、[8] p.1 |
| 正文提及编号 | [1]、[2]、[4] | [4]、[5]、[6] |
| 页面标记已引用 | [1]、[2]、[4] | [4]、[5]、[6] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 强化学习 · reinforcement learning · policy · RL · 算法 · algorithm · method |

**基线回答原文**

> 现有提供的片段中关于MusicRL里强化学习的相关信息如下：
> 1. 强化学习的使用方式：MusicRL利用强化学习微调模型，以最大化奖励[1]；它不同于仅适用于有限音乐领域或符号生成的以往方法，可从自身生成的原始音频中学习人类偏好，以改进全类型的音乐生成[1]；该工作使用了on-policy的数据[2]，属于从人类反馈进行微调的音乐生成系统[4]。
> 2. 关于具体使用的强化学习算法：所有提供的片段中均未提及具体的算法名称，相关信息存在缺口。

**增强回答原文**

> 关于MusicRL中强化学习的具体使用方式及所用算法，相关信息如下：
> 1. 强化学习的具体应用：
>    MusicRL是基于MusicLM基线的文本到音乐生成模型，通过强化学习（RL）完成微调，细分为三类变体：
>    - MusicRL-R：以自动计算的文本贴合度指标、音频保真度指标作为奖励函数，对MusicLM进行RL微调 [4,5,6]；
>    - MusicRL-U：收集用户与MusicLM交互产生的成对偏好数据集，基于该数据训练奖励模型，通过人类反馈强化学习（RLHF）对MusicLM进行微调 [4,5,6]；
>    - MusicRL-RU：先在文本贴合、音频质量的奖励函数上做RL微调，再基于用户偏好的奖励模型完成后续微调，是整体表现最优的变体 [5,6]。
> 2. 使用的算法：
>    核心使用强化学习（RL）技术，针对用户偏好部分采用了RLHF（人类反馈强化学习）方法，结合自动指标与用户偏好的多维度奖励设置实现音乐生成模型的微调 [4,5,6]。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面标为已引用

```text
. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and st
```

[2] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
R
and MusicRL-U achieve comparable performance, while MusicRL-RU is overall the preferred model.
eration systems and autoregressive music models suggests
that — given the proper reward functions— one could use
reinforcement learning to improve music generation.
Music generated given a prompt should exhibit three prop-
erties: adherence to the input text, high acoustic quality (ab-
sence of artifac
```

[4] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Ap
```

[5] [ICML 2024] MusicRL.pdf · 第 11 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Jaques, N., Ghandeharioun, A., Shen, J. H., Ferguson,
C., Lapedriza, A., Jones, N., Gu, S., and Picard, R.
Way off-policy batch deep reinforcement learning of
implicit human preferences in dialog. arXiv preprint
arXiv:1907.00456, 2019.
Jiang, N., Jin, S., Duan, Z., and Zhang, C. Rl-duet: Online
music accompaniment generation using deep reinfo
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 11 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Jaques, N., Ghandeharioun, A., Shen, J. H., Ferguson,
C., Lapedriza, A., Jones, N., Gu, S., and Picard, R.
Way off-policy batch deep reinforcement learning of
implicit human preferences in dialog. arXiv preprint
arXiv:1907.00456, 2019.
Jiang, N., Jin, S., Duan, Z., and Zhang, C. Rl-duet: Online
music accompaniment generation using deep reinforce-
ment learning. In Proceedings of the AAAI conference on
artiﬁcial intelligence, volume 34, pp. 710–718, 2020.
Karbasi, S. M., Haug, H. S., Kvalsund, M.-K., Krzyzaniak,
M. J., and Tørresen, J. A generative model for creating
musical rhythms with deep reinforcement learning. 2nd
Conference on AI Music Creativity, 2021.
Kharitonov, E., Vincent, D., Borsos, Z., Marinier, R., Girgin,
S., Pietquin, O., Shariﬁ, M., Tagliasacchi, M., and Zeghi-
dour, N. Speak, read and prompt: High-ﬁdelity text-to-
speech with minimal supervision. Transactions of the As-
sociation for Computational Linguistics, 11:1703–1718,
2023. URL https://api.seman
```

[2] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面未标引用

```text
in consistently high.
These fundamental issues of autoregressive generative mod-
els have been extensively observed and addressed in the
context of language modeling. For example, several works
have explored ﬁnetuning machine translation models to
maximize the BLEU score (Ranzato et al., 2016; Wu et al.,
2016) or summarization models to improve the relevant
ROUGE metric (Ranzato et al., 2016; Wu & Hu, 2018; Roit
et al., 2023). Such metrics are typically sequence-level,
and evaluate the output of a non-differentiable sampling
process (e.g., greedy decoding, temperature sampling).
This is typically circumvented by using a reinforcement
learning method which models the metric of interest of a
reward function and the generative model as a policy. The
underlying algorithmic similarity between such text gen-
1
```

[3] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
s derive
from music theory, which is an imperfect approximation of
human musical preferences. Jiang et al. (2020) ﬁnetune an
online music accompaniment generation model with four
reward models learned from data and rule-based reward
that assign -1 when a note is excessively repeated. Each
reward model corresponds to the probability of a chunk of
the generation given a context (the context and the chunk
to predict is different for each reward). These rewards are
learned with a masked language model (Devlin et al., 2019)
Figure 2. Given a dataset of music captions, MusicLM generates
audio samples that are scored with a reward function. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and styles, from lo-ﬁ
hip-hop to orchestral symphonies and modal jazz.
RL from human feedback. RLHF recently became a crit-
ical step in the training of conversational models used in
applications such as Bard (Gemini Team, 2023) or GPT-4
(OpenAI, 2023). RLHF has ﬁrst been applied to solve Atari
games (Christiano et al., 2017
```

[4] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
vices
such as Amazon Mechanical Turk1 uses a global workforce).
Especially in the context of music, this population gap can
have a signiﬁcant impact on the preferences (Trehub et al.,
2015). Collecting large scale user preferences data allows to
bridge the population gap and to collect considerably more
1https://www.mturk.com/
interactions in constrast with raters.
In this work, we introduce MusicRL, a text-to-music gen-
erative model ﬁnetuned with reinforcement learning. Start-
ing from a strong MusicLM baseline, we use an automatic
measure of text adherence as well as a new acoustic ﬁdelity
metric as reward functions to perform RL ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interact
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
M model ﬁnetuned on quality and text adherence reward. MusicRL-U is
ﬁnetuned on a reward model of user preferences. MusicRL-RU is ﬁnetuned sequentially on quality and adherence to text and then on a
reward model of user preferences. While every RLHF ﬁnetuned version of MusicLM signiﬁcantly outperforms MusicLM, MusicRL-R
and MusicRL-U achieve comparable performance, while MusicRL-RU is overall the preferred model.
eration systems and autoregressive music models suggests
that — given the proper reward functions— one could use
reinforcement learning to improve music generation.
Music generated given a prompt should exhibit three prop-
erties: adherence to the input text, high acoustic quality (ab-
sence of artifacts), and “musicality” or general pleasantness.
Automatic metrics have been proposed to quantify the text
adherence like Classiﬁer KLD (Yang et al., 2022) or Mu-
Lan Cycle Consistency (Agostinelli et al., 2023) as well as
acoustic quality with Fr´echet Audio Distance (Kilgour et al.,
2019). Such metrics could be used as
```

[6] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面标为已引用

```text
cement learning to maximize
sequence-level rewards. We design reward func-
tions related speciﬁcally to text-adherence and au-
dio quality with the help from selected raters, and
use those to ﬁnetune MusicLM intoMusicRL-R.
We deploy MusicLM to users and collect a sub-
stantial dataset comprising 300,000 pairwise pref-
erences. Using Reinforcement Learning from Hu-
man Feedback (RLHF), we train MusicRL-U,
the ﬁrst text-to-music model that incorporates hu-
man feedback at scale. Human evaluations show
that both MusicRL-R and MusicRL-U are pre-
ferred to the baseline. Ultimately, MusicRL-RU
combines the two approaches and results in the
best model according to human raters. Ablation
studies shed light on the musical attributes in-
ﬂuencing human preferences, indicating that text
adherence and quality only account for a part of
it. This underscores the prevalence of subjectivity
in musical appreciation and calls for further in-
volvement of human listeners in the ﬁnetuning of
music generation models. Website with samples.
1Googl
```

[7] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned 
```

[8] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Appre-
ciation of text-to-music models is particularly
subjective since the concept of musicality as well
as the speciﬁc intention behind a caption are user-
dependent (e.g. a caption such as “upbeat work-
out music” can map to a retro guitar solo or a
technopop beat). Not only this makes supervised
training of such mode
```

</details>


<a id="q8"></a>

### 8. 在 MusicRL 里，普通听众的意见是怎么一步步用来改进音乐生成的？

**改善。** 比基线多讲出成对偏好和反馈模型，链条仍不完整。

**证据覆盖**　增强 [4]、[5] 给出成对样本及用其拟合奖励模型，仍缺第 4–6 页对界面投票和训练的连续说明。

**回答与引用**　[5] 支持“偏好数据→拟合打分模型”。答复没有把同一提示下二选一、给新音乐打分、再用该分数更新生成器三个动作讲清。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·6个片段·9个关键词 |
| 全部候选编号及原页 | [1] p.3、[2] p.9、[3] p.3、[4] p.2、[5] p.1 | [1] p.3、[2] p.9、[3] p.8、[4] p.1、[5] p.2、[6] p.3 |
| 正文提及编号 | [1]、[4] | [3]、[4]、[5] |
| 页面标记已引用 | [1]、[4] | [3]、[4]、[5] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 意见 · preference · feedback · 听众 · raters · ratings · 普通听众 · 一步步用来改进音乐生成 |

**基线回答原文**

> 根据提供的片段内容，相关分析如下：
> 1. **作者主张**：MusicRL是首个整合数十万用户（含普通听众）反馈用于音乐生成模型RL微调的系统，结合人类反馈（含普通听众意见）可优化音乐生成效果 [1][4]；
> 2. **现有证据**：普通听众的意见以大规模用户反馈的形式被用于MusicRL的RL微调，且结合自动奖励与普通听众的人类反馈对模型进行微调（如将MusicRL-R微调为MusicRL-RU），可使生成效果优于其他方案 [1][4]；
> 3. **证据缺口**：提供的片段中未明确说明普通听众的意见用于改进音乐生成的完整“一步步”操作流程，仅提及普通听众反馈在模型优化中的部分应用，缺少具体步骤的详细描述。

**增强回答原文**

> 根据提供的片段内容，MusicRL中普通用户（普通听众）的意见用于改进音乐生成的核心步骤可归纳为：
> 1. **收集大规模用户反馈数据**：将预训练的MusicLM模型部署到普通用户群体，收集用户在交互过程中产生的共30万条成对音乐偏好数据，以此获取用户的主观音乐选择反馈[4][5]。
> 2. **训练整合普通用户反馈的生成模型**：利用上述大规模用户偏好数据集，采用基于人类反馈的强化学习（RLHF）方法，训练得到MusicRL-U模型，该模型是首个在文本到音乐生成场景中整合大规模普通用户反馈的系统[4][5]。
> 3. **结合多类反馈优化模型性能**：将基于自动指标（文本贴合度、音频质量）的奖励函数，与普通用户偏好训练得到的反馈模型相结合，微调得到MusicRL-RU模型，该模型的表现优于仅使用单一类型反馈的模型[3][5]。
>
> 注：现有片段未提供更细化的流程细节（如用户意见的具体处理逻辑、模型迭代的完整闭环等），仅明确了上述核心改进路径。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面标为已引用

```text
high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theor
```

[2] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[3] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and st
```

[4] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL-RU and show that this
models outperforms all alternatives more than 62% of the
time. To the best of our knowledge, this work is the ﬁrst
attempt at leveraging human feedback at scale to improve
an audio generative model.
2. Related Work
Music generation. While earlier approches to musical au-
dio generation were limit
```

[5] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Ap
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
 (e.g. diffusion or temperature sampling), which provides
diversity but also uncertainty on the outputs (e.g. in terms
of text-adherence or quality). Previous work (Kharitonov
et al., 2023) has circumvented this issue by sampling many
sequences, ranking them with a score function (e.g. a
reference-free audio quality estimator) and returning the
best candidate. This considerably increases inference cost
and requires well-deﬁned score functions.
MusicRL addresses these limitations by ﬁnetuning a
MusicLM (Agostinelli et al., 2023) model with reinforce-
ment learning, using reward functions derived from auto-
matic metrics, small scale high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theory (Jaques et al., 2017; Kotecha, 2018;
Guimaraes et al., 2017; Latif et al., 2023) or simple pat-
terns like repetitions (Karbasi et al., 2021). Jaques et al.
(2017) use a set of rules inspired by a melodic composition
theory (Gauldin, 1988) (e.g., stay in key, play motifs and
repeat them, avoid excessively repeating n
```

[2] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned 
```

[3] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
g to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform compara-
bly according to raters, as shown from Figure 1 and Table 1.
5.3. Takeaway
Our results demonstrate several key ﬁndings: (1)
MusicRL-R shows that RL-ﬁnetuning on text adherence
and quality rewards improves the generation quality of
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the trainin
```

[4] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Appre-
ciation of text-to-music models is particularly
subjective since the concept of musicality as well
as the speciﬁc intention behind a caption are user-
dependent (e.g. a caption such as “upbeat work-
out music” can map to a retro guitar solo or a
technopop beat). Not only this makes supervised
training of such models challenging, but it also
calls for integrating continuous human feedback
in their post-deployment ﬁnetuning. MusicRL is
a pretrained autoregressive MusicLM (Agostinelli
et al., 2023) model of discrete audio tokens ﬁne-
tuned with reinforcement learning to maximize
sequence-level rewards. We design reward func-
tions related speciﬁcally to text-adherence and au-
dio quality with the help from selected raters, and
use those to ﬁnetune MusicLM intoMusicRL-R.
We deploy MusicLM to users and collect a sub-
stantial dataset comprising 300,000 pairwise pref-
erences. Using Reinforcement Learning from Hu-
man Feedback (RLHF), we train MusicRL-U,
the ﬁrst text-to-music model that incorporates hu-
man feedback at scale. Human evaluations show
that both MusicRL-R and MusicRL-U are pre-
ferred to the baseline. Ultimately, MusicRL-RU
combines the two approaches and results in the
best model according to human raters. Ablation
studies shed light on the musical attributes in-
ﬂuencing human preferences, indicating that text
adherence and quality only account for a part of
it. This underscores the prevalence of subjectivity
in musical appreciation and calls for further in-
volvement of human listeners in the ﬁnetuning of
music generation models. Website with samples.
1Googl
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
vices
such as Amazon Mechanical Turk1 uses a global workforce).
Especially in the context of music, this population gap can
have a signiﬁcant impact on the preferences (Trehub et al.,
2015). Collecting large scale user preferences data allows to
bridge the population gap and to collect considerably more
1https://www.mturk.com/
interactions in constrast with raters.
In this work, we introduce MusicRL, a text-to-music gen-
erative model ﬁnetuned with reinforcement learning. Start-
ing from a strong MusicLM baseline, we use an automatic
measure of text adherence as well as a new acoustic ﬁdelity
metric as reward functions to perform RL ﬁnetuning. Hu-
man evaluations indicate that generations from the resulting
MusicRL-R are preferred over those from MusicLM 83%
of the time, as measured bywin/(win +loss). Secondly,
to explicitly align the model with human judgment, we
collect a dataset of pairwise preferences from users in-
teracting with MusicLM to ﬁt a reward model. Ablation
studies on the reward model trained on user interaction data
demonstrate that user preferences strongly correlate with
musicality. Extensive human evaluations reveal that the
music generations coming from the resulting MusicRL-U
are preferred over the base model 74% of the time. Thirdly,
we combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL-RU and show that this
models outperforms all alternatives more than 62% of the
time. To the best of our knowledge, this work is the ﬁrst
attempt at leveraging human feedback at scale to improve
an audio generative model.
2. Related Work
Music generation. While earlier approches to musical au-
dio generation were limit
```

[6] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
e probability of a chunk of
the generation given a context (the context and the chunk
to predict is different for each reward). These rewards are
learned with a masked language model (Devlin et al., 2019)
Figure 2. Given a dataset of music captions, MusicLM generates
audio samples that are scored with a reward function. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and styles, from lo-ﬁ
hip-hop to orchestral symphonies and modal jazz.
RL from human feedback. RLHF recently became a crit-
ical step in the training of conversational models used in
applications such as Bard (Gemini Team, 2023) or GPT-4
(OpenAI, 2023). RLHF has ﬁrst been applied to solve Atari
games (Christiano et al., 2017
```

</details>


<a id="q9"></a>

### 9. 读完 MusicRL，我怎么判断它生成的音乐真的更好听了？作者是怎么验证的？

**改善。** 补回 101 条提示和听评设计，部分数值引用仍不足。

**证据覆盖**　增强 [6] 有 101 条提示、生成样本和定量指标，[7]、[9] 有模型对比。九个窗口中均无 303，且未覆盖表 1 的完整四行。

**回答与引用**　这次没有把训练反馈人群当成最终验证人群。87% 对应 RU 对 MusicLM，应写明对手。MOS 排名的引用 [4]、[7] 未给出四行分数，胜率分母也未解释。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·9个片段·9个关键词 |
| 全部候选编号及原页 | [1] p.9、[2] p.8、[3] p.2、[4] p.3、[5] p.2 | [1] p.5、[2] p.6、[3] p.2、[4] p.9、[5] p.9、[6] p.6、[7] p.8、[8] p.3、[9] p.2 |
| 正文提及编号 | [1]、[2]、[4]、[5] | [4]、[6]、[7]、[9] |
| 页面标记已引用 | [1]、[2]、[4]、[5] | [4]、[6]、[7]、[9] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 读完 · 判断它生成 · 音乐真 · 更好听 · 验证 · evaluation · experiments · 作者 |

**基线回答原文**

> 作者主要通过人类偏好评估结合统计验证的方式，来证明MusicRL生成的音乐更受认可，相关证据如下：
> 1. 跨模型偏好对比：在评分者的盲选对比中，MusicRL-RU被强烈偏好，胜率达87%；相较于其他RL微调模型，对MusicRL-R胜率为66%，对MusicRL-U胜率为62%，且所有结果均通过Wilcoxon符号秩检验验证为统计显著 [2]；
> 2. 与基础模型的偏好对比：人类评估显示，MusicRL-U生成的音乐比基础模型更受偏好的时间占比为74% [5]；
> 3. 验证数据基础：该研究是首个整合数十万用户反馈用于音乐生成模型优化的工作，采用大规模用户反馈结合人类评分的方式开展验证 [4]。
>
> 现有验证依赖人类主观偏好判断，未提及直接测量用户对音乐感知改善的客观指标，相关方向为作者提出的未来工作 [1]。

**增强回答原文**

> 作者主要通过**定性人类偏好评估、平均意见得分（MOS）以及定量奖励指标**验证MusicRL生成音乐的质量，相关依据如下：
> 1. 评估设计：采用101个涵盖多样音乐类型的提示，生成各对比模型的音频样本开展侧面对比评估，同时以平均意见得分（MOS）作为评估指标；定量层面则用质量奖励、MuLan奖励、用户偏好奖励模型作为衡量维度 [6]。
> 2. 核心验证证据：
>    - 定性对比：所有经RL微调的MusicRL模型（MusicRL-R、MusicRL-U、MusicRL-RU等）在评分员偏好统计中均优于基线模型MusicLM；比如MusicRL-U的生成内容被偏好的概率达74%，MusicRL-RU对比其他模型的胜率超62%，其整体胜率达87%；且所有评估结果通过Wilcoxon符号秩检验证明具有统计显著性 [7][9]。
>    - 定量结果：实验的定量和定性结果均显示MusicRL系列模型相比预训练基线有持续改进；表1的MOS数据也表明所有RL微调模型的MOS均超过MusicLM，MusicRL-RU表现最优 [4][7]。
>
> 注：现有证据是通过标准化人类偏好评估和指标来间接体现“更好听”的主观感受，未发现对“好听”的直接定义类证据。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-RU is strongly preferred by the raters with a
87% win rate. When compared to the other RL-ﬁnetuned
models, MusicRL-RU achieves a win rate of 66% against
MusicRL-R, and 62% against MusicRL-U. All results
described above are statistically signiﬁcant according to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL-RU and show that this
models outperforms all alternatives more than 62% of the
time. To the best of our knowledge, this work is the ﬁrst
attempt at leveraging human feedback at scale to improve
an audio generative model.
2. Related Work
Music generation. While earlier approches to musical au-
dio generation were limit
```

[4] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面标为已引用

```text
high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theor
```

[5] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
ﬁt a reward model. Ablation
studies on the reward model trained on user interaction data
demonstrate that user preferences strongly correlate with
musicality. Extensive human evaluations reveal that the
music generations coming from the resulting MusicRL-U
are preferred over the base model 74% of the time. Thirdly,
we combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 5 页 · 界面未标引用

```text

responses are processed into 4 million descriptive sentences
about the music. We split 10,028 captions from Music-
Caps (Agostinelli et al., 2023) into 35,333 single sentences
describing music. Furthermore, we collect 23,906 short-
form music tags from MusicCaps. Additionally, we extend
the previous captions with the 300,000 prompts collected
from users, as described in Section 3.3. We randomly split
the data, using 90% for training and 10% for evaluation.
4.2. Training procedure
In the following experiments, we RL-ﬁnetune the MusicLM
model with the same RL algorithm and the same hyperpa-
rameters. The common decoding scheme is temperature
sampling with temperatureT = 0.99. The temperature was
chosen with subjective inspection to have a good quality-
diversity tradeoff for the generations of MusicLM. The
RL-ﬁnetuned models differs only with the reward function
employed during their training process.
5
```

[2] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R. We RL-ﬁnetune MusicLM for 20,000 train-
ing steps (1) with the MuLan reward, (2) with the quality
reward, and (3) with a linear combination of the MuLan
and the quality reward: the resulting models are respec-
tively called MusicRL-MuLan, MusicRL-Quality,
and MusicRL-R. Throughout our experiments, we nor-
malize the quality reward from [1; 5] to [0; 1] as preliminary
experiments have shown that the combination of the Mu-
Lan and the quality reward gives the best results when both
rewards are on the same scale. We still display in ﬁgures
the un-normalized scores.
MusicRL-U. We RL-ﬁnetune MusicLM for 5000 training
steps with the user preference re
```

[3] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-R  vs. MusicLM   
MusicRL-U  vs. MusicLM   
MusicRL-U  vs. MusicRL-R 
MusicRL-RU vs. MusicLM   
MusicRL-RU vs. MusicRL-U 
MusicRL-RU vs. MusicRL-R 
65.0
58.6
36.0
66.7
43.9
42.6
22.1
21.2
33.0
22.9
29.7
35.6
12.9
20.2
31.0
10.4
26.4
21.8
Win Tie Loss
Figure 1. Results of the qualitative side-by-side evaluation for the RLHF ﬁnetuned models. In each X vs. Y comparison, the green bar
corresponds to the percentage of times model X was preferred, the yellow bar to the percentage of ties and the red bar to the percentage
of times model Y was preferred. MusicRL-R is the MusicLM model ﬁnetuned on quality and text adherence reward. MusicRL-U is
ﬁnetuned on 
```

[4] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
entifying and retaining exam-
ples where users express a conﬁdent and clear preference
could reduce noise and improve the overall dataset quality.
Furthermore, focusing on techniques to train robust reward
models on smaller, but highly relevant datasets could facili-
tate research directions such as model personalization for
speciﬁc users.
8. Conclusion
In this work, we introduce MusicRL, the ﬁrst text-to-music
generative model aligned with human preferences. In a ﬁrst
set of experiments, we derive sequence-level reward func-
tions that inform on the adherence to the text and acoustic
quality, and we ﬁnetune a pretrained MusicLMmodel to opti-
mize these rewards with RL. The quantitative and qualitative
results show consistent improvements over the pretrained
baseline. We then show for the ﬁrst time that we can align
music generation with generic preferences from users. We
collect 300,000 user generated captions and audios through
a web interface to create a model of the user preferences.
This allows improving our model throu
```

[5] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned 
```

[6] [ICML 2024] MusicRL.pdf · 第 6 页 · 界面标为已引用

```text
between the model being
ﬁnetuned and MusicRL-R. The resulting model is called
MusicRL-RU. We ﬁnd that the sequential approach of ﬁrst
ﬁnetuning on MuLan and quality and then ﬁnetuning on the
user preference reward outperforms learning from the three
rewards at the same time. We hypothesize this comes from
the fact that it takes a small number of gradient steps (under
2000) before over optimizing on the user preference reward
while it takes around 10,000 steps to optimize the other re-
wards. Moreover, using the user preference reward model
in a ﬁnal stage in this matter may allow the model to align
better on the human preferences.
4.3. Evaluation
The main metrics we report in our experiments are the
quality reward, the MuLan reward, and the user preference
reward model. We report the metrics either against the train-
ing step to show progress along the training, or against the
KL divergence to the base model. This is typically used
as a proxy to measure the distance to the base checkpoint
and thus the retention of the original capabilities of the
model (Christiano et al., 2017; Roit et al., 2023).
For the qualitative evaluation, we use 101 diverse, internally-
collected prompts, representing a balanced range of musi-
cal genres (see Appendix A for the full list). We use these
prompts to generate audio samples from each evaluated
model. We
```

[7] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
MusicRL-RU is strongly preferred by the raters with a
87% win rate. When compared to the other RL-ﬁnetuned
models, MusicRL-RU achieves a win rate of 66% against
MusicRL-R, and 62% against MusicRL-U. All results
described above are statistically signiﬁcant according to a
post-hoc analysis using the Wilcoxon signed-rank test (Rey
& Neuh¨auser, 2011).
Table 1 summarizes results from all qualitative evaluations
by showing average mean opinion score (MOS) and number
of wins across all rating tasks, for each model. On both
metrics, all RL-ﬁnetuned models outperform MusicLM,
with MusicRL-RU being the best performing model.
Lastly, MusicRL-R and MusicRL-U perform 
```

[8] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
timator) and returning the
best candidate. This considerably increases inference cost
and requires well-deﬁned score functions.
MusicRL addresses these limitations by ﬁnetuning a
MusicLM (Agostinelli et al., 2023) model with reinforce-
ment learning, using reward functions derived from auto-
matic metrics, small scale high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theory (Jaques et al., 2017; Kotecha, 2018;
Guimaraes et al., 2017; Latif et al., 2023) or simple pat-
terns like repetitions (Karbasi et al., 2021). Jaques et al.
(2017) use a set of rules inspired by a melodic composition
theory (Gauldin, 1988) (e.g., stay in key, play motifs and
repeat them, avoid excessively repeating n
```

[9] [ICML 2024] MusicRL.pdf · 第 2 页 · 界面标为已引用

```text
ﬁt a reward model. Ablation
studies on the reward model trained on user interaction data
demonstrate that user preferences strongly correlate with
musicality. Extensive human evaluations reveal that the
music generations coming from the resulting MusicRL-U
are preferred over the base model 74% of the time. Thirdly,
we combine automatic rewards and human feedback to ﬁne-
tune MusicRL-R into MusicRL-RU and show that this
models outperforms all alternatives more than 62% of the
time. To the best of our knowledge, this work is the ﬁrst
attempt at leveraging human feedback at scale to improve
an audio generative model.
2. Related Work
Music generation. While earlier approches to musical au-
dio generation were limit
```

</details>


<a id="q10"></a>

### 10. MusicRL 学到的是每个人自己的口味，还是大家总体的偏好？这项工作还有哪些局限？

**持平。** 补充了多项局限，主问题仍被判为证据不足。

**证据覆盖**　增强 [7] 有 generic user preferences，[1] 有个性化未来方向，以及使用另一版 MusicLM 采集偏好的说明。

**回答与引用**　答复没有引用 [7] 来回答总体偏好。群体差异和非同策略数据有据，把消融发现和可能的改进方向列为已证实的缺陷则偏强。

| 记录 | 基线 | 增强 |
|---|---|---|
| 界面统计 | 1 篇、5 段，旧版仅向量检索 | 参考了1篇文献·8个片段·14个关键词 |
| 全部候选编号及原页 | [1] p.9、[2] p.9、[3] p.8、[4] p.17、[5] p.3 | [1] p.9、[2] p.8、[3] p.17、[4] p.1、[5] p.3、[6] p.8、[7] p.8、[8] p.3 |
| 正文提及编号 | [1]、[2]、[3]、[4] | [1]、[2]、[3]、[4]、[6] |
| 页面标记已引用 | [2]、[4] | [1]、[2]、[3]、[4]、[6] |
| 实际检索词 | 旧版仅向量检索 | MusicRL · 口味 · preference · feedback · 个人 · personalization · 学到 · 每个人自己 · 偏好 · 总体 · generic · 大家总体 · 局限 · limitations |

**基线回答原文**

> 现有提供的片段未明确回答MusicRL学到的是个人口味还是总体偏好相关问题，仅提及未来研究方向包括针对特定用户的模型个性化[2]，该问题的证据不足。
>
> 关于这项工作的局限，现有片段支持的相关内容如下：
> 1. 反馈与评估对齐存在局限：当前训练设置中，提供反馈以改进模型的普通用户与评估结果的选定评分员之间存在人群差异（population gap）[1,3]；
> 2. 所用评分员数据存在局限性和偏差[4]。

**增强回答原文**

> ### 关于MusicRL学到的是个人口味还是总体偏好
> 现有证据不足以明确结论。依据提供的片段，仅能确认：音乐欣赏具有主观性，用户对音乐的偏好受主观因素影响，不同用户对同一音乐的偏好存在差异[4,3]；MusicRL采用了大规模用户反馈数据及精选评分者的数据进行训练[1,4]，但原文未明确说明MusicRL模型最终学到的是针对个人的口味，还是全体用户的总体偏好，属于证据缺口。
>
> ### 这项工作的局限
> 1. **反馈与评估的群体差距**：现有设置中，提供反馈以改进模型的普通用户，与评估生成结果的精选评分者之间存在群体差异（population gap），是当前训练设置的局限[2,1]；
> 2. **非策略数据的使用缺陷**：本次工作收集的用户偏好数据，来自与RL微调所用版本不同的MusicLM，而非正在微调的模型生成的同策略（on-policy）数据，该设置存在不足[1]；
> 3. **用户偏好数据集的不足**：现有用户偏好数据集存在噪声，需优化以保留用户明确自信的偏好例子；且针对特定用户的模型个人化方向，现有工作未使用更小但高度相关的数据集训练，存在局限[1]；
> 4. **评分者数据的偏差**：用于训练的评分者数据存在局限性与偏差，缺乏真实场景下的生态效度，难以推广到真实用户的音乐偏好[3]；
> 5. **音乐属性建模的缺失**：定义和建模“musicality（音乐性）”是复杂任务，现有模型仅考虑文本契合度和音频质量，未充分覆盖影响用户偏好的全部音乐属性[6]；
> 6. **文本契合度的非核心性处理不足**：实验发现对用户偏好而言，文本prompt的契合度并非主要驱动因素，现有模型对该问题的处理未完全解决其影响[6]。

<details>
<summary>展开两版全部候选原文、文件名及页码</summary>

**基线**

[1] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面未标引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user p
```

[2] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
entifying and retaining exam-
ples where users express a conﬁdent and clear preference
could reduce noise and improve the overall dataset quality.
Furthermore, focusing on techniques to train robust reward
models on smaller, but highly relevant datasets could facili-
tate research directions such as model personalization for
speciﬁc users.
8. Conclusion
In this work, we introduce MusicRL, the ﬁrst
```

[3] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
hat user preference is inﬂu-
enced by music elements which go beyond text adherence
and audio quality.
7. Limitations and Future Work
Aligning feedback and evaluation. When training on user
preference data, a limitation of our current setup is the
8
```

[4] [ICML 2024] MusicRL.pdf · 第 17 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
D. Advantages of User Data
In Section 5, we show that we could leverage a model that was trained with human rater data to improve a music generation
model with RL. However, rater data have some limitations and biases.
In behavioural sciences, the ecological validity3 of a lab study refers its potential of generalization to the real world
(Lew
```

[5] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and st
```

**增强**

[1] [ICML 2024] MusicRL.pdf · 第 9 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
population gap between those who provide feedback to
improve the model (general users) and those who assess
the results (selected raters). A direction for future work is
to directly measure the perceived improvements from the
user’s perspective.
Using on-policy data. For the reasons explained in Sec-
tion 3.1, in this work we collected user preferences on a dif-
ferent version of MusicLM compared to the one used for RL
ﬁnetuning. A clear path for improvement is to iteratively
collect on-policy data (data generated by the model that is
being ﬁnetuned) and use it to update the model. Eventu-
ally, this would allow for real integrated feedback where
ﬁnetuned models are continuously deployed to collect new
feedback while improving the user experience.
Reﬁning the user preference dataset. Several interesting
research directions involve reﬁning the large user interac-
tion dataset. For instance identifying and retaining exam-
ples where users express a conﬁdent and clear preference
could reduce noise and improve the overall dataset quality.
Furthermore, focusing on techniques to train robust reward
models on smaller, but highly relevant datasets could facili-
tate research directions such as model personalization for
speciﬁc users.
8. Conclusion
In this work, we introduce MusicRL, the ﬁrst text-to-music
generative model aligned with human preferences. In a ﬁrst
set of experiments, we derive sequence-level reward func-
tions that inform on the adherence to the text and acoustic
quality, and we ﬁnetune a pretrained MusicLMmodel to opti-
mize these rewards with RL. The quantitative and qualitative
results 
```

[2] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
 evaluation dataset. These ﬁndings indicate that audio
quality is not the only driver of human preference, while be-
ing a better signal than text adherence. This is consistent
with our quantitative results in Section 5.1, where training
MusicRL-U improves marginally on the quality score.
Overall, this analysis shows that user preference is inﬂu-
enced by music elements which go beyond text adherence
and audio quality.
7. Limitations and Future Work
Aligning feedback and evaluation. When training on user
preference data, a limitation of our current setup is the
8
```

[3] [ICML 2024] MusicRL.pdf · 第 17 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
D. Advantages of User Data
In Section 5, we show that we could leverage a model that was trained with human rater data to improve a music generation
model with RL. However, rater data have some limitations and biases.
In behavioural sciences, the ecological validity3 of a lab study refers its potential of generalization to the real world
(Lewkowicz, 2001). In the context of music, it is crucial to experiment on real-world settings (Tervaniemi, 2023). Thomas &
Kellogg (1989) explore theecological validity concept in the context of interface design and say that ”User-related ecological
gaps are caused by characteristics of users - such as what motivates them
```

[4] [ICML 2024] MusicRL.pdf · 第 1 页 · 界面标为已引用

```text
MusicRL: Aligning Music Generation to Human Preferences
Geoffrey Cideron 1 Sertan Girgin 1 Mauro Verzetti1 Damien Vincent 1 Matej Kastelic 1 Zal´an Borsos 1
Brian McWilliams 1 Victor Ungureanu 1 Olivier Bachem 1 Olivier Pietquin 2 Matthieu Geist 2
L´eonard Hussenot 1 Neil Zeghidour 3 Andrea Agostinelli 1
Abstract
We propose MusicRL, the ﬁrst music generation
system ﬁnetuned from human feedback. Appre-
ciation of text-to-music models is particularly
subjective since the concept of musicality as well
as the speciﬁc intention behind a caption are user-
dependent (e.g. a caption such as “upbeat work-
out music” can map to a retro guitar solo or a
technopop beat). Not only this makes supervised
training of such models challenging, but it also
calls for integrating continuous human feedback
in their post-deployment ﬁnetuning. MusicRL is
a pretrained autoregressive MusicLM (Agostinelli
et al., 2023) model of discrete audio tokens ﬁne-
tuned with reinforcement learning to maximize
sequence-level rewards. We design reward func-
tions related speciﬁcally to text-adherence and au-
dio quality with the help from selected raters, and
use those to ﬁnetune MusicLM intoMusicRL-R.
We deploy MusicLM to users and collect a sub-
stantial dataset comprising 300,000 pairwise pref-
erences. Using Reinforcement Learning from Hu-
man Feedback (RLHF), we train MusicRL-U,
the ﬁrst text-to-music model that incorporates hu-
man feedback at scale. Human evaluations show
that both MusicRL-R and MusicRL-U are pre-
ferred to the baseline. Ultimately, MusicRL-RU
combines the two approaches and results in the
best model according to human raters. Ablation
studies shed light on the musical attributes in-
ﬂuencing human preferences, indicating that text
adherence and quality only account for a part of
it. This underscores the prevalence of subjectivity
in musical appreciation and calls for further in-
volvement of human listeners in the ﬁnetuning of
music generation models. Website with samples.
1Googl
```

[5] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
 (e.g. diffusion or temperature sampling), which provides
diversity but also uncertainty on the outputs (e.g. in terms
of text-adherence or quality). Previous work (Kharitonov
et al., 2023) has circumvented this issue by sampling many
sequences, ranking them with a score function (e.g. a
reference-free audio quality estimator) and returning the
best candidate. This considerably increases inference cost
and requires well-deﬁned score functions.
MusicRL addresses these limitations by ﬁnetuning a
MusicLM (Agostinelli et al., 2023) model with reinforce-
ment learning, using reward functions derived from auto-
matic metrics, small scale high-quality human ratings, and
large scale user feedback. To the best of our knowledge,
MusicRL is the ﬁrst music generation system that shows
the beneﬁts from integrating feedback from hundreds of
thousands of users.
RL-ﬁnetuning of music generation models. Most pre-
vious works in RL-ﬁnetuning music generation models
involve designing handmade reward signals based on prin-
ciples of music theor
```

[6] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面标为已引用

```text
hat is the user paying attention to when rating the audio?
We categorize generated music into three components which
might drive the users choice on their audio preferences: (1)
text adherence, (2) audio quality, and (3) musicality. In
particular, deﬁning and modeling musicality is a complex
task, which underscores our focus on human feedback as a
solution, moving beyond rule-based limitations.
6.1. Importance of the text input
To isolate the impact of text on pairwise preference evalua-
tion, we drop text tokens while training the reward model.
Accuracy remains stable as shown by Figure 6. Addition-
ally, we measure how often the clip with the highest MuLan
score corresponds to the preferred one. On the evaluation
set, these indicators only match 51.6% of the time, which is
very close to random accuracy. Overall, these ﬁndings in-
dicate that adherence to the text prompt was not a primary
driver of human preference in our experiment. This aligns
with our quantitative results in Section 5.1, which show no
signiﬁcant improvem
```

[7] [ICML 2024] MusicRL.pdf · 第 8 页 · 界面未标引用

```text
MusicLM; (2) MusicRL-U conﬁrms the ability to lever-
age generic user preferences data to improve MusicLM; (3)
MusicRL-RU outperforms all other models, demonstrat-
ing that the above reward signals are complementary and
can be constructively combined for the highest performance.
6. Understanding Human Feedback Through
the Lens of the Reward Model
0.0 0.5 1.0 1.5 2.0 2.5 3.0
Epochs over the trainin
```

[8] [ICML 2024] MusicRL.pdf · 第 3 页 · 界面未标引用

```text
. The RL
algorithm ﬁnetune the model to maximize the received reward.
loss on a music dataset. Yet, such methods only apply to
restricted musical domains (e.g. monophonic piano) or sym-
bolic generation. In contrast with previous work, MusicRL
learns human preferences from its own raw audio gener-
ations. This allows for improving music generation across
the whole spectrum of musical genres and st
```

</details>

## admin 单篇助手实测

十问结束后，新建「MusicRL阅读助手」。保存后刷新管理页回读，角色文字与默认助手逐字相同，有序 Skill 同为「阅读引导」，唯一勾选的材料为 `[ICML 2024] MusicRL.pdf`。原默认助手仍为全库范围。

模板依次为第 6、7、9 题的完整原文。在提问页选中专用助手后，分别点击三个模板，三次填入的草稿都与原题一致。第 9 题从输入框用 Enter 发送，返回「参考了1篇文献·7个片段·9个关键词」。展开首条后点击查看 PDF，预览停在第 5 / 17 页。这一轮单列，未计入十题结论。
