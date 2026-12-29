const art={
ore:['#87acc8','M4 21 8 11 18 5 26 10 30 21 20 28 9 27Z','M4 21 14 17 18 5 22 17 30 21M14 17 20 28 22 17'],
coal:['#6b7791','M3 23 7 12 15 9 18 5 26 9 29 23 19 28Z','M7 12 15 15 18 5M15 15 19 28 23 18 26 9'],
flax:['#e2b975','M10 27 16 6 20 3 20 11 26 6 18 24 16 29Z','M7 6 14 24M6 16 22 21M12 19 20 22'],
hide:['#cb8758','M4 9 10 4Q16 12 22 4L28 9Q20 17 28 23L21 28Q16 23 10 28L4 23Q12 16 4 9Z','M11 11Q15 15 10 22'],
grain:['#f5c05b','M6 26 11 20Q4 17 6 12L13 16Q10 7 14 6L17 11Q20 3 26 4L23 12 28 14 20 18 24 21 14 22Z','M5 28 23 8'],
herb:['#85c579','M15 24Q2 23 5 9Q14 10 15 19Q13 7 23 3Q26 14 18 19Q23 15 29 16Q27 25 15 24Z','M12 29 21 9M15 23 8 14'],
crystal:['#ba90fa','M7 19 12 7 22 3 26 13 20 25 10 29Z','M10 29 14 14 22 3M14 14 26 13M12 7 14 14 20 25'],
blade:['#aecfe6','M4 26 11 19 8 14 13 16 24 4 29 3 28 9 16 20 18 25 13 22 7 29Z','M13 19 27 5M8 14 18 25'],
mail:['#8faeff','M3 15 6 7 12 4Q16 13 20 4L27 7 30 15 24 16 24 27 9 27 9 16Z','M8 10 16 15 24 10M9 18 16 22 24 18'],
cloak:['#bb86dc','M4 26 11 9Q16 0 21 9L28 26 16 29Z','M11 9Q16 15 21 9M16 12 11 26'],
pack:['#ce9756','M6 27 6 11Q6 6 11 6H21Q26 6 26 11V27Z','M12 6V3H20V6M6 13Q16 20 26 13M14 15V20H18V15'],
stew:['#f39459','M3 15Q16 9 29 15Q26 28 16 28Q6 28 3 15Z','M3 15Q16 22 29 15M11 10Q8 7 12 4M19 10Q17 7 20 3'],
tonic:['#ee7684','M12 4H20V12C34 22 22 29 16 29S-2 22 12 12Z','M12 8H20M7 18H25M12 21V24']
}
export function icon(id){
 const [color,shape,lines]=art[id]
 return `<svg aria-hidden="true" width="36" height="36" viewBox="0 0 36 36" style="flex:none;vertical-align:middle"><rect x=".5" y=".5" width="35" height="35" rx="7" fill="#12151d" stroke="${color}" stroke-opacity=".46"/><g transform="translate(2 2)" stroke-linejoin="round" stroke-linecap="round"><path fill="${color}" stroke="#10151c" d="${shape}"/><path fill="none" stroke="#fff" opacity=".58" stroke-width="1.6" d="${lines}"/></g></svg>`
}
