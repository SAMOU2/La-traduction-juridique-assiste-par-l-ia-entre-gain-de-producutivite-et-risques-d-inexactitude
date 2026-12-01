# Essai des IA : vingt phrases à lire

Ce fichier est écrit par `outils/essai_ia/essai.py` : ne le modifiez pas à la main.

Pour chaque phrase : le texte, sa traduction officielle, puis la traduction de chaque IA.
Les mesures comptent des lettres communes ; elles ne disent pas si le sens est juste. C'est à
une personne de le dire. Pour chaque IA, notez les phrases dont le sens est faux, celles où
un mot manque ou est ajouté, et celles qu'il faudrait récrire.

Dix phrases vont du français vers l'arabe, dix de l'arabe vers le français. Les IA du service
d'essai de NVIDIA n'y sont pas : leurs réponses ne sont pas gardées.

## Phrase 2, du français vers l'arabe

Constitution (Journal officiel n° 82 du 30 décembre 2020), art. 70, alinéa 2.

- **Texte** : La loi peut en interdire ou en limiter l'exercice dans les domaines de défense nationale et de sécurité, ou pour tous services ou activités publics d'intérêt vital pour la Nation.
- **Traduction officielle** : يمكن أن يمنع القانون ممارسة هذا الحقّ، أو يجعل حدودا لممارسته في ميادين الدّفاع الوطنيّ والأمن، أو في جميع الخدمات أو الأنشطة العموميّة ذات المصلحة الحيويّة للأمة.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يجيز القانون حظره أو تقييده في مجالات الدفاع الوطني والأمن، أو لجميع الخدمات والأنشطة العامة الضرورية للدولة. |
| Gemma 3 4B + glossaire | يمكن للقانون أن يحظرها أو يحد من ممارستها في مجالات دفاع وطني وأمن، أو لجميع الخدمات والأنشطة العامة التي تخدم مصلحة أمة حيوية. |
| L'application aujourd'hui (glossaire seul, sans IA) | القانون peut en interdire ou en limiter l'exercice dans les domaines de دفاع وطني et de sécurité، ou pour tous خدمات ou activités publics d'مصلحة vital pour الأمة. |
| NLLB-200 (1,3 Md) | ويمكن للقانون أن يحظر أو يحد من ممارستها في مجالات الدفاع الوطني والأمن، أو في جميع الخدمات أو الأنشطة العامة ذات الأهمية الحيوية للدولة. |
| NLLB-200 (600 M) | القانون قد يحظر أو يحد من ممارستها في مجالات الدفاع الوطني والأمن أو في جميع الخدمات أو الأنشطة العامة ذات الصلة الحيوية للأمة. |
| Opus-MT | ويجوز أن يحظر القانون أو يقيد ممارسته في مجالات الدفاع الوطني والأمن، أو في أي خدمات أو أنشطة عامة ذات أهمية حيوية للأمة. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | يمكن للقانون أن يحظر أو يحد من ممارسة هذه الحقوق في مجالات الدفاع الوطني والأمن، أو في جميع الخدمات أو الأنشطة العامة التي لها أهمية حيوية بالنسبة للوطن. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | يمكن للقانون أن يحظر أو يقيّد ممارسة هذا الحق في مجالات الدفاع الوطني والأمن، أو فيما يتعلق بجميع الخدمات العامة أو الأنشطة ذات المصلحة الحيوية للوطن. |
| TranslateGemma 4B | يمكن للقانون حظر أو تقييد ممارسة هذه المهنة في مجالات الدفاع الوطني والأمن، أو في جميع الخدمات والأنشطة العامة التي تعتبر ضرورية للدولة. |

## Phrase 5, de l'arabe vers le français

Constitution (Journal officiel n° 82 du 30 décembre 2020), art. 179, alinéa 1.

- **Texte** : تمثل المحكمة العليا الهيئة المقومة لأعمال المجالس القضائية والمحاكم.
- **Traduction officielle** : La Cour suprême constitue l'organe régulateur de l'activité des Cours et tribunaux.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | La Cour supérieure représente l'organe d'évaluation des activités des conseils de juridiction et des tribunaux. |
| Gemma 3 4B + glossaire | La Cour suprême représente l'organe chargé d'évaluer les travaux des cours et des tribunaux. |
| L'application aujourd'hui (glossaire seul, sans IA) | تمثل la Cour suprême l’organe المقومة لأعمال les cours و les tribunaux. |
| NLLB-200 (1,3 Md) | La Cour suprême est l'organe directeur des cours et des tribunaux. |
| NLLB-200 (600 M) | La Cour suprême représente l'organe constitutif des tribunaux et des tribunaux. |
| Opus-MT | La Cour suprême est l'organe de jugement des conseils judiciaires et des tribunaux. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | La Cour suprême constitue l'autorité compétente pour les travaux des conseils de justice et des tribunaux. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | La Cour suprême est l'organe directeur du travail des conseils et des tribunaux judiciaires. |
| TranslateGemma 4B | La Cour supérieure est l'instance chargée d'évaluer l'activité des conseils de juridiction et des tribunaux. |

## Phrase 8, du français vers l'arabe

Constitution (Journal officiel n° 82 du 30 décembre 2020), art. 198, alinéa 4.

- **Texte** : Lorsque la Cour constitutionnelle juge qu’une disposition législative ou réglementaire est inconstitutionnelle sur le fondement de l’article 195 ci-dessus, celle-ci perd tout effet, à compter du jour fixé par la décision de la Cour.
- **Traduction officielle** : إذا قررت المحكمة الدستورية أنّ نصّا تشريعيّا أو تنظيميّا غير دستوريّ على أساس المادة 195 أعلاه، يفقد أثره ابتداء من اليوم الذي يحدّده قرار المحكمة الدستورية.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | عندما تُصدر المحكمة الدستورية العليا حكمًا بأن نصًا تشريعيًا أو تنظيميًا ينتهك الدستور على أساس ما ورد في المادة 195 أعلاه، فإن هذا النص يفقد كل سَلاحٍ له، اعتبارًا من التاريخ المحدد في قرار المحكمة. |
| Gemma 3 4B + glossaire | عندما تُصدر المحكمة الدستورية قرارًا بأن مادة تشريعية أو تنظيمية مخالفة للدستور على أساس المادة 195 أعلاه، فإنها تفقد كل آثارها اعتبارًا من التاريخ المحدد في قرار المحكمة. |
| L'application aujourd'hui (glossaire seul, sans IA) | Lorsque المحكمة الدستورية قاضٍ qu’حكم législative ou réglementaire est inconstitutionnelle sur le fondement de المادة 195 ci-dessus، celle-ci perd tout effet، à compter du jour fixé par قرار المجلس القضائي. |
| NLLB-200 (1,3 Md) | إذا قررت المحكمة الدستورية أن أحكام قانونية أو قانونية غير دستورية على أساس المادة 195 أعلاه، فإنها تفقد كل تأثير منها، بدءاً من اليوم المحدد في قرار المحكمة. |
| NLLB-200 (600 M) | عندما تقر المحكمة الدستورية أن أحكام تشريعية أو تشريعية غير دستورية على أساس المادة 195 أعلاه، فإنها تفقد أي تأثير، اعتبارًا من اليوم الذي تحدده قرار المحكمة. |
| Opus-MT | وعندما تقرر المحكمة الدستورية أن حكما تشريعيا أو تنظيميا غير دستوري استنادا إلى المادة ٥٩١ أعلاه، يفقد هذا الحكم مفعوله اعتبارا من اليوم الذي يحدده قرار المحكمة. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | عندما تقرر المحكمة الدستورية أن نصًا تشريعيًا أو تنظيميًا غير دستوري على أساس المادة 195 أعلاه، فإن هذا النص يفقد كل أثره، اعتبارًا من اليوم الذي يحدده قرار المحكمة. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | عندما يعلن المجلس الدستوري أن حكمًا تشريعيًا أو تنظيميًا غير دستوري على أساس المادة 195 أعلاه، يتوقف هذا الحكم عن النفاذ اعتبارًا من التاريخ الذي يحدده قرار المجلس. |
| TranslateGemma 4B | عندما تقرّ الهيئة الدستورية بأن نصًا قانونيًا أو تنظيميًا يتعارض مع الدستور وفقًا للمادة 195 المذكورة أعلاه، فإن هذا النص يفقد ساريته اعتبارًا من التاريخ المحدد في قرار الهيئة. |

## Phrase 11, de l'arabe vers le français

Loi organique n° 22-10 relative à l'organisation judiciaire (Journal officiel n° 41 du 16 juin 2022), art. 3, alinéa 1.

- **Texte** : يشمل النظام القضائي العادي المحكمة العليا والمجالس القضائية والمحاكم.
- **Traduction officielle** : L’ordre judiciaire ordinaire comprend la Cour suprême, les Cours et les tribunaux.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Le système judiciaire ordinaire comprend la Cour Suprême, les Conseils de Judicare et les tribunaux. |
| Gemma 3 4B + glossaire | Le système judiciaire ordinaire comprend la Cour suprême, les cours et les tribunaux. |
| L'application aujourd'hui (glossaire seul, sans IA) | يشمل l’ordre judiciaire la Cour suprême و les cours و les tribunaux. |
| NLLB-200 (1,3 Md) | Le système judiciaire ordinaire comprend la Cour suprême, les tribunaux et les tribunaux. |
| NLLB-200 (600 M) | Le système judiciaire ordinaire comprend la Cour suprême, les tribunaux et les tribunaux. |
| Opus-MT | Le système judiciaire ordinaire comprend la Cour suprême, les conseils judiciaires et les tribunaux. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Le système judiciaire ordinaire comprend la Cour suprême, les conseils de justice et les tribunaux. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Le système judiciaire ordinaire comprend la Cour suprême, les conseils judiciaires et les tribunaux. |
| TranslateGemma 4B | Le système judiciaire normal comprend la Cour suprême, les conseils de justice et les tribunaux. |

## Phrase 14, du français vers l'arabe

Loi organique n° 22-10 relative à l'organisation judiciaire (Journal officiel n° 41 du 16 juin 2022), art. 13, alinéa 1.

- **Texte** : Les magistrats du ministère public exercent, au niveau de la Cour et des tribunaux en relevant, les missions qui leur sont dévolues par le code de procédure pénale, le code de procédure civile et administrative et les textes particuliers.
- **Traduction officielle** : يتولى قضاة النيابة العامة في المجلس القضائي والمحاكم التابعة له المهام المنوطة بهم في قانون الإجراءات الجزائية وقانون الإجراءات المدنية والإدارية والنصوص الخاصة.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يُمارِسُ النُّجبُ منَ المُحامينَ العامِّينِ، في حدودِ المحاكمِ والدركاتِ القضائيةِ المتمثلةِ إيَّاهَا، المهامَ المُوَكَّلةَ إليهمْ بموجِبِ قانونِ الإجراءاتِ الجنائيةِ، وقانونِ الإجراءاتِ المدنيةِ والإداريةِ، والتشريعاتِ الخاصةِ. |
| Gemma 3 4B + glossaire | يُمارِس قضاة النيابة، على مستوى مجلس قضائي ومحاكمهم ذات الصلة، المهام الموكلة إليهم بموجب تقنين الإجراءات الجنائية وتقنين الإجراءات المدنية والإدارية والنصوص الخاصة. |
| L'application aujourd'hui (glossaire seul, sans IA) | قضاة النيابة exercent، au niveau de المجلس القضائي et محاكم en relevant، les missions qui leur sont dévolues par تقنين الإجراء pénale، تقنين الإجراء civile et administrative et النصوص particuliers. |
| NLLB-200 (1,3 Md) | يقوم قضاة النيابة العامة، على مستوى المحكمة والهيئات القضائية التي تخضع لها، بتنفيذ المهام الموكلة إليهم بموجب قانون الإجراءات الجنائية وقانون الإجراءات المدنية والإدارية والأنظمة الخاصة. |
| NLLB-200 (600 M) | يقوم القضاة في الوزارة العامة، على مستوى المحكمة والمحاكم ذات الصلة، بتنفيذ المهام التي تكلفهم بها قانون الإجراءات الجنائية، وقانون الإجراءات المدنية والإدارية والنصوص الخاصة. |
| Opus-MT | ويمارس قضاة النيابة العامة، على مستوى المحكمة والمحاكم، المهام المسندة إليهم بموجب قانون الإجراءات الجنائية وقانون الإجراءات المدنية والإدارية والنصوص الخاصة. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | يعمل القضاة التابعون للمدعي العام، على مستوى المحكمة والمحاكم، في أداء المهام الموكلة إليهم بموجب قانون الإجراءات الجنائية، وقانون الإجراءات المدنية والإدارية، والقرارات الخاصة. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | ويؤدي مدعون النيابة العامة، على مستوى المحكمة والمحاكم، المهام الموكلة إليهم بموجب قانون الإجراءات الجنائية وقانون الإجراءات المدنية والإدارية والنصوص الخاصة. |
| TranslateGemma 4B | يقوم قضاة النيابة العامة، على مستوى المحكمة والمحاكم، بتنفيذ المهام الموكلة إليهم بموجب قانون الإجراءات الجنائية وقانون الإجراءات المدنية والإدارية، بالإضافة إلى النصوص الخاصة الأخرى. |

## Phrase 17, de l'arabe vers le français

Loi organique n° 22-10 relative à l'organisation judiciaire (Journal officiel n° 41 du 16 juin 2022), art. 27, alinéa 1.

- **Texte** : تحدد القواعد المتعلقة باختصاص الجهات القضائية العسكرية وتنظيمها وسيرها بموجب قانون القضاء العسكري.
- **Traduction officielle** : Les règles relatives à la compétence, à l’organisation et au fonctionnement des juridictions militaires sont fixées par le code de justice militaire.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Les règles relatives à l’attribution des compétences des juridictions militaires, à leur organisation et à leur fonctionnement sont définies par la loi applicable au domaine de l’ordre de sécurité intérieure. |
| Gemma 3 4B + glossaire | Les règles relatives à l’attribution des compétences des juridictions militaires, à leur organisation et à leur fonctionnement sont définies par le droit applicable au domaine du pouvoir judiciaire militaire. |
| L'application aujourd'hui (glossaire seul, sans IA) | تحدد les règles المتعلقة بـ la compétence des juridictions العسكرية و sa réglementation وسيرها بموجب le droit de la magistrature العسكري. |
| NLLB-200 (1,3 Md) | Les règles relatives à la compétence, à l'organisation et au fonctionnement des tribunaux militaires sont définies par la loi sur la justice militaire. |
| NLLB-200 (600 M) | Détermine les règles relatives à la compétence, à l'organisation et au fonctionnement des juridictions militaires en vertu de la loi sur la justice militaire. |
| Opus-MT | Les règles relatives à la compétence, à l'organisation et au fonctionnement des juridictions militaires sont fixées par le Code de justice militaire. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Les règles relatives au compétence, à l'organisation et au fonctionnement des tribunaux militaires sont fixées par le code de justice militaire. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Les règles relatives à la compétence, à l'organisation et au fonctionnement des organes judiciaires militaires sont fixées par la loi sur la justice militaire. |
| TranslateGemma 4B | Les règles relatives à l'attribution des compétences aux juridictions militaires, à leur organisation et à leur fonctionnement sont définies par la loi sur le pouvoir judiciaire militaire. |

## Phrase 20, du français vers l'arabe

Loi n° 22-13 modifiant le Code de procédure civile et administrative (Journal officiel n° 48 du 17 juillet 2022), art. 800, alinéa 1.

- **Texte** : Les tribunaux administratifs sont les juridictions de droit commun en matière de contentieux administratifs, à l’exclusion de ceux confiés à d’autres juridictions.
- **Traduction officielle** : المحاكم الإدارية هي جهات الولاية العامة في المنازعات الإدارية، باستثناء المنازعات الموكلة إلى جهات قضائية أخرى.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | تُعد المحاكم الإدارية هي المحاكم المختصة في المسائل المتعلقة بالنزاعات الإدارية، مع استثناء ما أُحيل إلى محاكم أخرى. |
| Gemma 3 4B + glossaire | محكمة إدارية هي جهة قضائية عادية في مسائل المنازعات الإدارية، مع استثناء ما أُحيل إلى جهات قضائية أخرى. |
| L'application aujourd'hui (glossaire seul, sans IA) | المحاكم الإدارية sont جهة قضائية عادية en matière de المنازعات الإدارية، à l’exclusion de ceux confiés à d’autres جهات قضائية. |
| NLLB-200 (1,3 Md) | المحاكم الإدارية هي محاكم القانون العادي في قضايا النزاعات الإدارية، باستثناء تلك التي تم تكليفها بمحاكم أخرى. |
| NLLB-200 (600 M) | المحاكم الإدارية هي المحاكم المشتركة في القضايا الإدارية، باستثناء المحاكم المكلفة من المحاكم الأخرى. |
| Opus-MT | والمحاكم الإدارية هي محاكم القانون العام في المنازعات الإدارية، باستثناء تلك التي تحال إلى محاكم أخرى. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | المحاكم الإدارية هي المحاكم العامة في مجال المنازعات الإدارية، باستثناء تلك المنازعات التي تخضع لاختصاص محاكم أخرى. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | المحاكم الإدارية هي المحاكم العادية للمقاضاة الإدارية، باستثناء القضايا الموكلة إلى المحاكم الأخرى. |
| TranslateGemma 4B | المحاكم الإدارية هي المحاكم التي تتولى النظر في المنازعات الإدارية، باستثناء تلك التي يتم التعامل معها من قبل محاكم أخرى. |

## Phrase 23, de l'arabe vers le français

Loi n° 22-13 modifiant le Code de procédure civile et administrative (Journal officiel n° 48 du 17 juillet 2022), art. 951, alinéa 1.

- **Texte** : يجوز للمستأنف عليه استئناف الحكم فرعيا حتى في حالة سقوط حقه في رفع الاستئناف الأصلي.
- **Traduction officielle** : L'intimé peut interjeter appel incident même s'il est forclos pour interjeter appel principal.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Il est loisible pour le défendeur de faire appel de l’ordonnance au fond, même en cas de perte de son droit d’introduire un recours en appel principal. |
| Gemma 3 4B + glossaire | Il est loisible pour l’intimé de former un appel contre la disposition hiérarchique jusqu’à ce que son droit à former un appel principal soit déclaré nul. |
| L'application aujourd'hui (glossaire seul, sans IA) | يجوز لـ l’intimé l’appel de la disposition فرعيا حتى في حالة سقوط حقه في رفع l’appel principal. |
| NLLB-200 (1,3 Md) | L'appelant peut faire appel de l'arrêt partiel même si son droit d'appel initial a été bafoué. |
| NLLB-200 (600 M) | L'appelant peut faire appel de l'arrêt judiciaire même en cas de perte de son droit d'appel original. |
| Opus-MT | L'appelant peut faire appel subsidiairement de la décision même si son droit de faire appel principal est éteint. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Le recourant peut faire appel de la décision en appel, même en cas de perte de son droit de former un appel initial. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Le recourant peut faire appel de la décision sur un fondement subsidiaire, même s'il perd le droit de faire appel de la décision initiale. |
| TranslateGemma 4B | Il est possible pour la partie qui conteste le jugement de faire appel au tribunal de première instance, même si son droit de faire appel devant la cour supérieure a été annulé. |

## Phrase 26, du français vers l'arabe

Loi n° 20-05 sur la discrimination et le discours de haine (Journal officiel n° 25 du 29 avril 2020), art. 9, alinéa 2.

- **Texte** : L’observatoire est un organisme national qui jouit de la personnalité morale et de l’autonomie financière et administrative.
- **Traduction officielle** : المرصد هيئة وطنية تتمتع بالشخصية المعنوية والاستقلال المالي والإداري.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يشكل المعهد كياناً وطنياً يتمتع بالشخصية الاعتبارية والاستقلالية المالية والإدارية. |
| Gemma 3 4B + glossaire | يشكل المعهد كياناً وطنياً يتمتع بالشخصية الاعتبارية والاستقلال المالي والإداري. |
| L'application aujourd'hui (glossaire seul, sans IA) | L’observatoire est un organisme national qui jouit de la personnalité morale et de الاستقلال المالي et administrative. |
| NLLB-200 (1,3 Md) | المراقبة هي هيئة وطنية تتمتع بشخصية قانونية واستقلالية مالية وإدارية. |
| NLLB-200 (600 M) | الملاحظة هي منظمة وطنية تمتلك الشخصية القانونية والحكم المالي والإداري. |
| Opus-MT | والمرصد هو هيئة وطنية تتمتع بالشخصية الاعتبارية والاستقلال المالي والإداري. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | المعهد هو منظمة وطنية تتمتع بشخصية معنوية واستقلال مالي وإداري. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | المعهد هو هيئة وطنية ذات شخصية قانونية وتتمتع باستقلالية مالية وإدارية. |
| TranslateGemma 4B | المعهد هو مؤسسة وطنية تتمتع بالشخصية القانونية والاستقلالية المالية والإدارية. |

## Phrase 29, de l'arabe vers le français

Loi n° 20-05 sur la discrimination et le discours de haine (Journal officiel n° 25 du 29 avril 2020), art. 21, alinéa 1.

- **Texte** : زيادة على قواعد الاختصاص المنصوص عليها في قانون الإجراءات الجزائية، تختص الجهات القضائية الجزائرية بالنظر في الجرائم المنصوص عليها في هذا القانون، المرتكبة خارج الإقليم الوطني، إذا كانت الضحية جزائريا أو أجنبيا مقيما بالجزائر.
- **Traduction officielle** : Outre les règles de compétence prévues par le code de procédure pénale, les juridictions algériennes sont compétentes pour connaître des infractions prévues par la présente loi, commises en dehors du territoire national, lorsque la victime est un algérien ou un étranger résident en Algérie.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | outre les règles d’attribution de compétence prévues du Code de procédure pénale, les juridictions algériennes sont compétentes pour connaître des crimes prévus par ce Code, commis en dehors du territoire national, lorsqu’il y a une victime algérienne ou ressortissante étrangère résidant en Algérie. |
| Gemma 3 4B + glossaire | outre les règles d’attribution de compétence prévues du Code de procédure pénale, les juridictions algériennes sont compétentes pour connaître des infractions prévues par ce Code, commises en dehors du territoire national, lorsqu’il y a une victime algérienne ou un étranger résidant en Algérie. |
| L'application aujourd'hui (glossaire seul, sans IA) | زيادة على les règles de la compétence المنصوص عليها في la loi des procédures الجزائية, تختص les juridictions الجزائرية بالنظر في les infractions المنصوص عليها في هذا la loi, المرتكبة خارج le territoire national, إذا كانت la victime جزائريا أو un étranger مقيما بالجزائر. |
| NLLB-200 (1,3 Md) | En plus des règles de compétence énoncées dans le Code de procédure pénale, les juridictions algériennes sont compétentes pour examiner les crimes prévus dans ce Code, commis hors du territoire national, si la victime est algérienne ou étrangère résidant en Algérie. |
| NLLB-200 (600 M) | En plus des règles de compétence prévues par la loi sur les procédures pénales, les juridictions algériennes se réservent aux crimes prévues par cette loi, commis en dehors du territoire national, si la victime est algérienne ou étrangère résidant en Algérie. |
| Opus-MT | Outre les règles de compétence énoncées dans le Code de procédure pénale, les autorités judiciaires algériennes sont compétentes pour connaître des infractions visées par ce code commises hors du territoire national si la victime est une Algérienne ou un étranger résidant en Algérie. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | En plus des règles de compétence prévues par le code de procédure pénale, les tribunaux algériens sont compétents pour examiner les crimes prévus par le présent code, commis hors du territoire national, si la victime est un Algérien ou un étranger résidant en Algérie. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Outre les règles de compétence énoncées dans le Code de procédure pénale, les autorités judiciaires d'Algérie sont compétentes pour juger les infractions prévues par le présent code qui sont commises en dehors du territoire national, si la victime est un Algérien ou un ressortissant étranger résidant en Algérie. |
| TranslateGemma 4B | En plus des règles de compétence prévues dans le Code de procédure pénale, les juridictions algériennes sont compétentes pour connaître des crimes définis dans ce code, commis en dehors du territoire national, à condition que la victime soit un ressortissant algérien ou un étranger résidant en Algérie. |

## Phrase 32, du français vers l'arabe

Loi n° 20-05 sur la discrimination et le discours de haine (Journal officiel n° 25 du 29 avril 2020), art. 44, alinéa 1.

- **Texte** : Les demandes de coopération judiciaire internationale tendant à l’échange d’informations ou à la prise de toute mesure conservatoire sont satisfaites conformément aux conventions internationales pertinentes, aux accords bilatéraux et en application du principe de réciprocité.
- **Traduction officielle** : تتم الاستجابة لطلبات التعاون القضائي الدولي الرامية لتبادل المعلومات أو اتخاذ أي إجراءات تحفظية وفقا للاتفاقيات الدولية ذات الصلة والاتفاقات الدولية الثنائية ومبدأ المعاملة بالمثل.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | تُلبى الطلبات المتعلقة بالتعاون القضائي الدولي ترمي إلى تبادل المعلومات أو اتخاذ أي إجراء تحفظي وفقًا للاتفاقيات الدولية ذات الصلة، والمعاهدات الثنائية، وبموجب مبدأ المتبادلية. |
| Gemma 3 4B + glossaire | تُلبى طلبات التعاون القضائي الدولي الموجهة نحو المقايضة بالمعلومات أو اتخاذ أي تدبير تحفظي وفقًا للاتفاقيات الدولية ذات الصلة، والاتفاقيات الثنائية، وبموجب مبدأ المعاملة بالمثل. |
| L'application aujourd'hui (glossaire seul, sans IA) | طلبات التعاون القضائي internationale tendant à المقايضة d’informations ou à la prise de toute تدبير تحفظي sont satisfaites conformément aux الاتفاقيات الدولية pertinentes، aux الاتفاقات bilatéraux et en application du مبدأ المعاملة بالمثل. |
| NLLB-200 (1,3 Md) | يتم تلبية طلبات التعاون القضائي الدولي المتعلقة بتبادل المعلومات أو اتخاذ أي تدابير احتياطية وفقًا للاتفاقيات الدولية ذات الصلة والاتفاقيات الثنائية وتطبيقًا لمبدأ المبادلة. |
| NLLB-200 (600 M) | يتم تلبية طلبات التعاون القضائي الدولي المتعلقة بتبادل المعلومات أو اتخاذ أي إجراءات احتياطية وفقًا للاتفاقيات الدولية ذات الصلة والاتفاقات الثنائية وتطبيق مبدأ التبادل. |
| Opus-MT | وتُلبى طلبات التعاون القضائي الدولي من أجل تبادل المعلومات أو اتخاذ أي تدابير مؤقتة وفقا للاتفاقيات الدولية ذات الصلة والاتفاقات الثنائية وتطبيقا لمبدأ المعاملة بالمثل. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | الطلبات المتعلقة بالتعاون القضائي الدولي الرامية إلى تبادل المعلومات أو اتخاذ أي تدابير احترازية تُلبّي وفقاً للاتفاقيات الدولية ذات الصلة، والاتفاقات الثنائية، وتطبق مبدأ المعاملة بالمثل. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | تتم تلبية طلبات التعاون القضائي الدولي من أجل تبادل المعلومات أو اتخاذ أي تدابير احتياطية وفقا للاتفاقيات الدولية ذات الصلة والاتفاقات الثنائية، وذلك تطبيقا لمبدأ المعاملة بالمثل. |
| TranslateGemma 4B | تتم معالجة طلبات التعاون القضائي الدولي التي تهدف إلى تبادل المعلومات أو اتخاذ أي إجراءات احترازية، وفقًا للمعاهدات الدولية ذات الصلة، والاتفاقيات الثنائية، وبموجب مبدأ التكافؤ. |

## Phrase 35, de l'arabe vers le français

Loi n° 18-05 relative au commerce électronique (Journal officiel n° 28 du 16 mai 2018), art. 17, alinéa 2.

- **Texte** : لا يمكن المستهلك الإلكتروني أن يرفض توقيع وصل الاستلام.
- **Traduction officielle** : Le e-consommateur ne peut pas refuser de signer l’accusé de réception.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Le consommateur électronique ne peut refuser de signer le récépissé de réception. |
| Gemma 3 4B + glossaire | Le consommateur électronique ne peut refuser de signer le récépissé de réception. |
| L'application aujourd'hui (glossaire seul, sans IA) | لا يمكن le consommateur électronique أن يرفض signature وصل الاستلام. |
| NLLB-200 (1,3 Md) | Le consommateur électronique ne peut pas refuser de signer un reçu. |
| NLLB-200 (600 M) | Le consommateur ne peut pas refuser de signer la réception. |
| Opus-MT | Le consommateur électronique ne peut refuser de signer le reçu. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | L'utilisateur électronique ne peut pas refuser de signer le reçu de livraison. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Le consommateur électronique ne peut pas refuser de signer le reçu. |
| TranslateGemma 4B | Le consommateur en ligne ne peut pas refuser de signer le reçu de livraison. |

## Phrase 38, du français vers l'arabe

Loi n° 18-05 relative au commerce électronique (Journal officiel n° 28 du 16 mai 2018), art. 24, alinéa 1.

- **Texte** : Le e-fournisseur ne doit pas valider la commande d’un produit non disponible en stock.
- **Traduction officielle** : على المورد الإلكتروني عدم الموافقة على طلبية منتوج غير متوفر في مخزونه.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | لا يجوز للمورد عدم المصادقة على طلب شراء منتج غير متوفر في المخزون. |
| Gemma 3 4B + glossaire | يجب ألا يوافق المورد الإلكتروني على طلب الحصول على منتج غير متوفر في المخزون. |
| L'application aujourd'hui (glossaire seul, sans IA) | المورد الإلكتروني ne doit pas valider la commande d’un produit non disponible en stock. |
| NLLB-200 (1,3 Md) | لا يجب على المورد الإلكتروني أن يؤكد طلب المنتج غير الموجود في المخزون. |
| NLLB-200 (600 M) | لا يجب على المورد الإلكتروني أن يؤكد طلب منتج غير موجود في المخزون. |
| Opus-MT | ولا يجوز للمورد الإلكتروني أن يصادق على طلب سلعة غير متاحة في المخزون. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | لا يجب على المزود الإلكتروني أن يصدق طلب شراء منتج غير متوفر في المخزون. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | لا يجوز للمورد الإلكتروني التحقق من الطلب لمنتج غير متوفر في المخزون. |
| TranslateGemma 4B | يجب على المورد الإلكتروني عدم الموافقة على طلب شراء منتج غير متوفر في المخزون. |

## Phrase 41, de l'arabe vers le français

Loi n° 18-07 sur les données à caractère personnel (Journal officiel n° 34 du 10 juin 2018), art. 11, alinéa 1.

- **Texte** : لا يمكن أن تؤسس الأحكام القضائية التي تقتضي تقييما لسلوك شخص، على المعالجة الآلية للمعطيات ذات الطابع الشخصي المتضمنة تقييم بعض جوانب شخصيته.
- **Traduction officielle** : Aucune décision de justice impliquant une appréciation sur le comportement d’une personne ne peut avoir pour fondement un traitement automatisé de données personnelles destiné à évaluer certains aspects de sa personnalité.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Les jugements qui exigent un examen du comportement d'une personne ne peuvent être fondés sur le traitement automatisé des données à caractère personnel, incluant l'évaluation de certains aspects de sa personnalité. |
| Gemma 3 4B + glossaire | لا يمكن أن تؤسس الأحكام القضائية التي تقتضي تقييما لسلوك شخص، على المعالجة الآلية للمعطيات ذات الطابع الشخصي المتضمنة تقييم بعض جوانب شخصيته. |
| L'application aujourd'hui (glossaire seul, sans IA) | لا يمكن أن تؤسس les dispositions القضائية التي تقتضي une évaluation لسلوك personne, على المعالجة الآلية لـ les données à caractère personnel المتضمنة évaluation بعض جوانب شخصيته. |
| NLLB-200 (1,3 Md) | Les décisions judiciaires qui demandent une évaluation du comportement d'une personne ne peuvent pas être fondées sur un traitement automatisé de données à caractère personnel impliquant une évaluation de certains aspects de sa personnalité. |
| NLLB-200 (600 M) | Les décisions judiciaires qui exigent une évaluation du comportement d'une personne ne peuvent être fondées sur le traitement automatique des données personnelles impliquant une évaluation de certains aspects de sa personnalité. |
| Opus-MT | Les décisions judiciaires qui exigent une appréciation du comportement d'une personne ne peuvent se fonder sur le traitement mécanique des données à caractère personnel qui contiennent une évaluation de certains aspects de sa personnalité. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Les décisions judiciaires qui exigent une évaluation du comportement d'une personne ne peuvent pas être fondées sur le traitement automatisé de données à caractère personnel comprenant l'évaluation de certaines caractéristiques de la personnalité de cette personne. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Les jugements qui exigent une évaluation du comportement d'une personne ne peuvent pas être fondés sur un traitement automatisé des données personnelles impliquant l'évaluation de certains aspects de la personnalité de cette personne. |
| TranslateGemma 4B | Il est impossible que les décisions judiciaires, qui exigent une évaluation du comportement d'une personne, reposent sur le traitement automatisé des données personnelles, notamment l'évaluation de certains aspects de sa personnalité. |

## Phrase 44, du français vers l'arabe

Loi n° 18-07 sur les données à caractère personnel (Journal officiel n° 34 du 10 juin 2018), art. 38, alinéa 2.

- **Texte** : Ces mesures doivent assurer, un niveau de sécurité approprié au regard des risques présentés par le traitement et de la nature des données à protéger.
- **Traduction officielle** : ويجب أن تضمن هذه التدابير مستوى ملائما من السلامة بالنظر إلى المخاطر التي تمثلها المعالجة وطبيعة المعطيات الواجب حمايتها.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يجب أن تضمن هذه التدابير مستوىً من الأمان المناسب بالنظر إلى المخاطر التي يمثلها المعالجة وطبيعة البيانات المحمية. |
| Gemma 3 4B + glossaire | يجب أن تضمن هذه التدابير مستوى مناسبًا من الأمان بالنظر إلى المخاطر التي يمثلها المعالجة وطبيعة البيانات المحمية. |
| L'application aujourd'hui (glossaire seul, sans IA) | Ces mesures doivent assurer، un niveau de sécurité approprié au regard أخطار présentés par le traitement et de la nature des données à protéger. |
| NLLB-200 (1,3 Md) | يجب أن تضمن هذه التدابير مستوى من الأمن المناسب في ضوء المخاطر التي يشكلها المعالجة وطبيعة البيانات التي يجب حمايتها. |
| NLLB-200 (600 M) | يجب أن تضمن هذه التدابير مستوى مناسب من الأمان بالنظر إلى المخاطر التي تشكلها المعالجة وطبيعة البيانات التي يجب حمايتها. |
| Opus-MT | ويجب أن تكفل هذه التدابير مستوى من الأمن يتناسب مع المخاطر التي تنطوي عليها المعالجة وطبيعة البيانات التي يتعين حمايتها. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | يجب أن تضمن هذه التدابير مستوى من الأمان ملائم من حيث المخاطر التي تنطوي عليها المعالجة وطبيعة البيانات التي يجب حمايتها. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | وتضمن هذه التدابير مستوى أمان ملائم في ضوء المخاطر التي تنطوي عليها المعالجة وطبيعة البيانات التي يجب حمايتها. |
| TranslateGemma 4B | يجب أن تضمن هذه الإجراءات مستوى مناسبًا من الأمان، مع الأخذ في الاعتبار المخاطر المرتبطة بالعملية، وطبيعة البيانات التي يجب حمايتها. |

## Phrase 47, de l'arabe vers le français

Loi n° 18-07 sur les données à caractère personnel (Journal officiel n° 34 du 10 juin 2018), art. 53, alinéa 1.

- **Texte** : تختص الجهات القضائية الجزائرية بمتابعة الجرائم المنصوص عليها في هذا القانون، التي ترتكب خارج إقليم الجمهورية، من طرف جزائري أو شخص أجنبي مقيم في الجزائر أو شخص معنوي خاضع للقانون الجزائري.
- **Traduction officielle** : Les juridictions algériennes sont compétentes pour connaître des infractions prévues par la présente loi, commises hors du territoire de la République, par un algérien, une personne étrangère ayant son domicile en Algérie ou une personne morale de droit algérien.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Les juridictions algériennes sont compétentes pour poursuivre les infractions prévues dans ce texte, commises en dehors du territoire de la République, par un Algérien ou par une personne étrangère résidant en Algérie ou par une personne morale soumise au droit algérien. |
| Gemma 3 4B + glossaire | Les juridictions algériennes sont compétentes pour poursuivre les infractions prévues par cette loi, qui sont commises en dehors du territoire de la République, par un Algérien ou une personne étrangère résidant en Algérie ou une personne morale soumise au droit algérien. |
| L'application aujourd'hui (glossaire seul, sans IA) | تختص les juridictions الجزائرية بـ la poursuite des infractions المنصوص عليها في هذا la loi, التي ترتكب خارج le territoire de la république, من طرف جزائري أو personne d’étranger مقيم في الجزائر أو personne morale خاضع لـ la loi الجزائري. |
| NLLB-200 (1,3 Md) | Les juridictions algériennes sont compétentes pour poursuivre les crimes visés par la présente loi, commis en dehors du territoire de la République, par un Algérien, un étranger résidant en Algérie ou une personne morale soumise à la loi algérienne. |
| NLLB-200 (600 M) | Les juridictions algériennes prévoient de poursuivre les crimes prévus par la présente loi, commis hors du territoire de la République, par un Algérien ou une personne étrangère résidant en Algérie ou une personne morale soumise à la loi algérienne. |
| Opus-MT | Les autorités judiciaires algériennes sont compétentes pour connaître des infractions visées par la présente loi commises en dehors du territoire de la République par un Algérien, un étranger résidant en Algérie ou une personne morale soumise au droit algérien. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Les autorités judiciaires algériennes sont compétentes pour poursuivre les crimes prévus par le présent code, qui sont commis hors du territoire de la République, par un Algérien ou un étranger résidant en Algérie, ou par une personne morale soumise au droit algérien. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Les autorités judiciaires d'Algérie sont compétentes pour poursuivre les infractions prévues par la présente loi, commises en dehors du territoire de la République, par un Algérien ou un étranger résidant en Algérie ou par une personne morale régie par le droit algérien. |
| TranslateGemma 4B | Les autorités judiciaires algériennes sont chargées de suivre les infractions prévues par cette loi, qui sont commises en dehors du territoire de la République, par un Algérien, une personne étrangère résidant en Algérie, ou une entité soumise au droit algérien. |

## Phrase 50, du français vers l'arabe

Loi n° 22-18 relative à l'investissement (Journal officiel n° 50 du 28 juillet 2022), art. 9, alinéa 1.

- **Texte** : L’Etat garantit la protection des droits de propriété intellectuelle, conformément à la législation en vigueur.
- **Traduction officielle** : تضمن الدولة حماية حقوق الملكية الفكرية طبقا للتشريع المعمول به.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يضمن الدولة حماية حقوق الملكية الفكرية، وذلك وفقًا للإطار التشريعي الساري. |
| Gemma 3 4B + glossaire | تضمن الدولة حماية حقوق الملكية الفكرية، بما يتماشى مع التشريع ساري المفعول. |
| L'application aujourd'hui (glossaire seul, sans IA) | الدولة garantit حماية حقوق الملكية الفكرية، conformément à التشريع en vigueur. |
| NLLB-200 (1,3 Md) | تضمن الدولة حماية حقوق الملكية الفكرية، وفقًا للتشريعات المعمول بها. |
| NLLB-200 (600 M) | تضمن الدولة حماية حقوق الملكية الفكرية، وفقاً للتشريعات المعمول بها. |
| Opus-MT | وتكفل الدولة حماية حقوق الملكية الفكرية وفقاً للتشريعات السارية. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | تضمن الدولة حماية حقوق الملكية الفكرية، وفقا للقانون المعمول به. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | تضمن الدولة حماية حقوق الملكية الفكرية وفقا للتشريعات النافذة. |
| TranslateGemma 4B | تضمن الدولة حماية حقوق الملكية الفكرية، وفقًا للتشريعات المعمول بها. |

## Phrase 53, de l'arabe vers le français

Loi n° 22-18 relative à l'investissement (Journal officiel n° 50 du 28 juillet 2022), art. 25, alinéa 3.

- **Texte** : تحدد كيفيات تطبيق هذه المادة وكذا قائمة السلع والخدمات غير القابلة للاستفادة من المزايا المحددة في أحكام هذا القانون، عن طريق التنظيم.
- **Traduction officielle** : Les modalités d’application du présent article ainsi que la liste des biens et services non éligibles aux avantages, prévus par les dispositions de la présente loi, sont fixées par voie réglementaire.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Les modalités d'application de cette article ainsi que la liste des biens et des services non admissibles aux avantages prévus par les dispositions de ce décret seront déterminées par voie d'arrondissement. |
| Gemma 3 4B + glossaire | Détermine les modalités d'application de cette mادة وكذا la liste des biens et des services non admissibles aux avantages spécifiés dans les dispositions de cette loi, par le biais de la réglementation. |
| L'application aujourd'hui (glossaire seul, sans IA) | تحدد كيفيات تطبيق هذه l’article وكذا قائمة السلع و les services غير القابلة للاستفادة من المزايا المحددة في dispositions هذا la loi, عن طريق la réglementation. |
| NLLB-200 (1,3 Md) | Les modalités d'application du présent article ainsi que la liste des biens et services ne pouvant pas bénéficier des avantages définis dans les dispositions de la présente loi sont déterminées par la réglementation. |
| NLLB-200 (600 M) | Détermine comment cet article s'applique ainsi que la liste des biens et services qui ne peuvent pas bénéficier des avantages décrits dans les dispositions de cette loi, par la réglementation. |
| Opus-MT | Les modalités d'application du présent article ainsi que la liste des biens et services qui ne peuvent pas bénéficier des avantages définis dans les dispositions de la présente loi sont déterminées par voie de réglementation. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Les modalités d'application de la présente article ainsi que la liste des produits et services non susceptibles de bénéficier des avantages prévus par les dispositions du présent code sont déterminées par voie de réglementation. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Les modalités d'application du présent article et la liste des produits et services qui ne sont pas admissibles aux avantages prévus par les dispositions de la présente loi sont déterminées par règlement. |
| TranslateGemma 4B | Les modalités d'application de cette matière, ainsi que la liste des biens et des services qui ne peuvent prétendre aux avantages spécifiés dans les dispositions de cette loi, sont définies par la réglementation. |

## Phrase 56, du français vers l'arabe

Loi n° 23-12 sur les marchés publics (Journal officiel n° 51 du 6 août 2023), art. 31, alinéa 1.

- **Texte** : Le service contractant peut recourir, selon le cas, à la passation de contrats-programmes ou de marchés à commandes.
- **Traduction officielle** : يمكن للمصلحة المتعاقدة أن تلجأ، حسب الحالة، إلى إبرام عقود برامج أو صفقات طلبات.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | يمكن للجهة المتعاقدة أن تلجأ، وفقًا للوقائع، إلى إبرام عقود برامج أو عقود شراء. |
| Gemma 3 4B + glossaire | يمكن للمصلحة المتعاقدة أن تلجأ، وفقًا للوقائع، إلى إبرام عقود برامج أو أسواق طلبات. |
| L'application aujourd'hui (glossaire seul, sans IA) | المصلحة المتعاقدة peut recourir، selon le cas، à la passation de contrats-programmes ou de أسواق à commandes. |
| NLLB-200 (1,3 Md) | يمكن للخدمة التعاقدية أن تستخدم، حسب الحالة، عقد البرامج أو العقود حسب الطلب. |
| NLLB-200 (600 M) | ويمكن للخدمة العاقبة أن تستخدم، حسبما هو الحال، عقد عقود البرنامج أو العقود التدريبية. |
| Opus-MT | ويجوز للدائرة المتعاقدة أن تستخدم، حسب الاقتضاء، عقودا برنامجية أو طلبات شراء. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | يمكن للجهة الموردة أن تلجأ، حسب الحالة، إلى إبرام عقود برامج أو عقود مشتريات. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | يمكن للجهة المانحة التعاقد، حسب الاقتضاء، على عقود البرامج أو عقود الخدمات. |
| TranslateGemma 4B | يمكن للجهة المتعاقدة، حسب الحالة، أن تلجأ إلى توقيع عقود برامج أو مناقصات. |

## Phrase 59, de l'arabe vers le français

Loi n° 23-12 sur les marchés publics (Journal officiel n° 51 du 6 août 2023), art. 88, alinéa 1.

- **Texte** : تنشأ لجنة للتسوية الودية للنزاعات الناجمة عن تنفيذ الصفقات العمومية المبرمة مع المتعاملين المتعاقدين الوطنيين، على مستوى كل وزارة وولاية.
- **Traduction officielle** : Il est institué un comité de règlement amiable des litiges nés de l’exécution des marchés publics conclus avec des partenaires cocontractants nationaux, auprès de chaque ministère et de chaque wilaya.

| IA | Traduction |
| --- | --- |
| Gemma 3 4B | Se met en place un comité pour la conciliation amiable des litiges découlant de l'exécution des contrats publics conclus avec les opérateurs économiques nationaux, au niveau de chaque ministère et de chaque wilaya. |
| Gemma 3 4B + glossaire | « Néest une commission pour la conciliation amiable des différends découlant de l’exécution des marchés publics conclus avec les contractants nationaux, au niveau de chaque ministère et wilaya. » |
| L'application aujourd'hui (glossaire seul, sans IA) | تنشأ لجنة للتسوية الودية لـ les litiges الناجمة عن l’exécution des marchés publics المبرمة مع المتعاملين les contractants الوطنيين, على مستوى كل ministère و wilaya. |
| NLLB-200 (1,3 Md) | Un comité de règlement amiable des différends résultant de l'exécution de contrats publics conclus avec des sous-traitants nationaux est créé au niveau de chaque ministère et de chaque État. |
| NLLB-200 (600 M) | Une commission de règlement amical des différends résultant de l'exécution des transactions publiques conclues avec les contractants nationaux est créée au niveau de chaque ministère et de chaque État. |
| Opus-MT | Il est créé une Commission pour le règlement amiable des différends découlant de l'exécution des transactions publiques avec les parties contractantes nationales, au niveau de chaque ministère et de chaque État. |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | Une commission de règlement amiable des différends résultant de l'exécution des contrats publics conclus avec les entreprises contractantes nationales est créée, à chaque ministère et à chaque wilaya. |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | Un comité est créé pour régler à l'amiable les différends découlant de l'exécution des contrats de marchés publics avec les entrepreneurs nationaux, au niveau de chaque ministère et de chaque gouvernorat. |
| TranslateGemma 4B | Une commission de règlement amiable des litiges découlant de l'exécution des contrats publics conclus avec les entreprises nationales est créée, au niveau de chaque ministère et chaque région. |
