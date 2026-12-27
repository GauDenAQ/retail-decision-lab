const RESEARCH = {
  "notice": "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận",
  "schema": 1,
  "evidence": "sha256_lf.json",
  "studies": {
    "P02": {
      "primary": {
        "n": 12,
        "mean_k": 971.48661064,
        "sd_k": 248.32566257,
        "ci95_k": [
          813.70801206,
          1129.26520922
        ],
        "positive": 12,
        "zero": 0,
        "negative": 0
      },
      "pure": {
        "n": 12,
        "mean_k": 3.44702524,
        "sd_k": 57.35769522,
        "ci95_k": [
          -32.99631564,
          39.89036611
        ],
        "positive": 6,
        "zero": 0,
        "negative": 6
      },
      "mid": {
        "n": 12,
        "mean_k": 174.00987958,
        "sd_k": 249.29672538,
        "ci95_k": [
          15.61429712,
          332.40546204
        ],
        "positive": 10,
        "zero": 0,
        "negative": 2
      },
      "probe": {
        "n": 12,
        "mean_k": 843.41972992,
        "sd_k": 789.11369527,
        "ci95_k": [
          342.04080808,
          1344.79865175
        ],
        "positive": 10,
        "zero": 0,
        "negative": 2
      },
      "price": {
        "n": 12,
        "mean_k": -163.68206632,
        "sd_k": 343.67778595,
        "ci95_k": [
          -382.04451373,
          54.68038108
        ],
        "positive": 5,
        "zero": 0,
        "negative": 7
      },
      "unit": "nghìn đồng / 1.000 hồ sơ / 12 tháng",
      "phase": "reused_development",
      "training_n": 18,
      "grid_q": [
        0.25,
        0.5,
        0.625,
        0.75,
        1.0
      ],
      "contrast": "max regret(option) − max regret(robust)",
      "grid_worst_regret_k": {
        "none": 40943.82193448,
        "fixed": 38801.84760371,
        "nominal": 15996.91010896,
        "immediate": 15604.77533304,
        "option": 7433.83081332,
        "floor": 40943.82193448,
        "mid": 6636.35408227,
        "pure": 6465.79122792,
        "robust": 6462.34420269,
        "blind120": 7088.00828125,
        "plugin": 6240.48427597,
        "probe": 6244.58855134
      },
      "robust_profit_at_25_k": -5417.5594406,
      "posthoc_4620": {
        "regular70_k": 4793.98838825,
        "thin70_k": -803.46255326,
        "strict70_k": -322.08713612,
        "delta75_low_k": -455.60469452,
        "delta75_high_k": 367.75502767
      },
      "stop": "Chưa xác định giá trị của phần ngoài mẫu thì giữ quyền không mở."
    },
    "P03": {
      "unit": "nghìn đồng trên toàn kỳ",
      "phase": "reused_development",
      "contrast": "dated − bucket, base, 20 bp",
      "primary": {
        "n": 30,
        "mean_k": 2416.14890361,
        "sd_k": 2822.81714377,
        "ci95_k": [
          1362.09165918,
          3470.20614804
        ],
        "positive": 27,
        "zero": 1,
        "negative": 2
      },
      "fixed_20bp": {
        "base": {
          "effect": {
            "n": 30,
            "mean_k": 2416.14890361,
            "sd_k": 2822.81714377,
            "ci95_k": [
              1362.09165918,
              3470.20614804
            ],
            "positive": 27,
            "zero": 1,
            "negative": 2
          },
          "scores_k": {
            "keep": 0.0,
            "uniform": -18956.85817203,
            "nominal": 45608.32026973,
            "bucket": 44975.86064824,
            "dated": 47392.00955185
          },
          "worst_seed": 4512,
          "min_effect_k": -769.98930827,
          "negative_dated": 0
        },
        "lag": {
          "effect": {
            "n": 30,
            "mean_k": 2275.89127538,
            "sd_k": 2774.12671899,
            "ci95_k": [
              1240.01533437,
              3311.7672164
            ],
            "positive": 27,
            "zero": 1,
            "negative": 2
          },
          "scores_k": {
            "keep": 0.0,
            "uniform": -20015.94165191,
            "nominal": 43549.15389442,
            "bucket": 42422.94143581,
            "dated": 44698.8327112
          },
          "worst_seed": 4512,
          "min_effect_k": -1023.92931492,
          "negative_dated": 0
        },
        "late": {
          "effect": {
            "n": 30,
            "mean_k": -816.35631742,
            "sd_k": 2487.06964615,
            "ci95_k": [
              -1745.04338584,
              112.33075099
            ],
            "positive": 13,
            "zero": 1,
            "negative": 16
          },
          "scores_k": {
            "keep": 0.0,
            "uniform": -23339.29416919,
            "nominal": 39950.46863981,
            "bucket": 41947.94398163,
            "dated": 41131.5876642
          },
          "worst_seed": 4517,
          "min_effect_k": -6313.92553732,
          "negative_dated": 0
        },
        "stress": {
          "effect": {
            "n": 30,
            "mean_k": 1773.88393977,
            "sd_k": 2031.82952635,
            "ci95_k": [
              1015.18632578,
              2532.58155375
            ],
            "positive": 27,
            "zero": 1,
            "negative": 2
          },
          "scores_k": {
            "keep": 0.0,
            "uniform": -40827.15325334,
            "nominal": 5690.64901968,
            "bucket": 4580.53803129,
            "dated": 6354.42197106
          },
          "worst_seed": 4512,
          "min_effect_k": -1740.47485148,
          "negative_dated": 8
        },
        "reversal": {
          "effect": {
            "n": 30,
            "mean_k": 1547.27911942,
            "sd_k": 4423.66251218,
            "ci95_k": [
              -104.54360958,
              3199.10184841
            ],
            "positive": 20,
            "zero": 1,
            "negative": 9
          },
          "scores_k": {
            "keep": 0.0,
            "uniform": -29142.58571142,
            "nominal": -15600.15470812,
            "bucket": -8671.46489063,
            "dated": -7124.18577121
          },
          "worst_seed": 4517,
          "min_effect_k": -9332.21385237,
          "negative_dated": 22
        }
      },
      "posthoc_base": {
        "fixed": {
          "break_even_bp": 1357.64128321,
          "posthoc_fieller_bp": [
            400.6666413,
            null
          ],
          "effect_by_bp": {
            "0": {
              "n": 30,
              "mean_k": 2416.14890361,
              "sd_k": 2822.81714377,
              "ci95_k": [
                1362.09165918,
                3470.20614804
              ],
              "positive": 27,
              "zero": 1,
              "negative": 2
            },
            "25": {
              "n": 30,
              "mean_k": 2371.65723755,
              "sd_k": 2849.91286974,
              "ci95_k": [
                1307.48228277,
                3435.83219234
              ],
              "positive": 25,
              "zero": 1,
              "negative": 4
            },
            "100": {
              "n": 30,
              "mean_k": 2238.1822394,
              "sd_k": 3016.60096969,
              "ci95_k": [
                1111.76492517,
                3364.59955363
              ],
              "positive": 25,
              "zero": 1,
              "negative": 4
            },
            "250": {
              "n": 30,
              "mean_k": 1971.23224309,
              "sd_k": 3658.01144644,
              "ci95_k": [
                605.30832066,
                3337.15616552
              ],
              "positive": 22,
              "zero": 1,
              "negative": 7
            },
            "500": {
              "n": 30,
              "mean_k": 1526.31558258,
              "sd_k": 5235.11503037,
              "ci95_k": [
                -428.5084964,
                3481.13966155
              ],
              "positive": 20,
              "zero": 1,
              "negative": 9
            }
          },
          "extra_peak_k": -96734.34486271,
          "slope_k_per_bp": -1.77966664
        },
        "full": {
          "break_even_bp": 237.14449928,
          "posthoc_fieller_bp": [
            157.67250953,
            355.0147285
          ],
          "effect_by_bp": {
            "0": {
              "n": 30,
              "mean_k": 2719.64774057,
              "sd_k": 2508.11516601,
              "ci95_k": [
                1783.10214588,
                3656.19333525
              ],
              "positive": 26,
              "zero": 0,
              "negative": 4
            },
            "25": {
              "n": 30,
              "mean_k": 2432.93987375,
              "sd_k": 2424.80669487,
              "ci95_k": [
                1527.50217344,
                3338.37757407
              ],
              "positive": 26,
              "zero": 0,
              "negative": 4
            },
            "100": {
              "n": 30,
              "mean_k": 1572.81627332,
              "sd_k": 2335.94488781,
              "ci95_k": [
                700.56011708,
                2445.07242955
              ],
              "positive": 25,
              "zero": 0,
              "negative": 5
            },
            "250": {
              "n": 30,
              "mean_k": -147.43092756,
              "sd_k": 2873.09963329,
              "ci95_k": [
                -1220.26396215,
                925.40210703
              ],
              "positive": 14,
              "zero": 0,
              "negative": 16
            },
            "500": {
              "n": 30,
              "mean_k": -3014.50959569,
              "sd_k": 4869.87204843,
              "ci95_k": [
                -4832.9497038,
                -1196.06948758
              ],
              "positive": 9,
              "zero": 0,
              "negative": 21
            }
          },
          "extra_peak_k": 223028.98854009,
          "slope_k_per_bp": -11.46831467
        }
      },
      "stop": "Dừng nếu lợi ích so với giữ nguyên âm hoặc chưa kiểm được nguồn bù."
    },
    "P13": {
      "unit": "nghìn đồng / 180 máy / 14 ngày",
      "phase": "locked_simulation_evaluation",
      "training_n": 32,
      "contrast": "premium − simple, operating cost, shift",
      "primary": {
        "n": 150,
        "mean_k": 1320.67333333,
        "sd_k": 336.07151078,
        "ci95_k": [
          1266.45128681,
          1374.89537986
        ],
        "positive": 150,
        "zero": 0,
        "negative": 0
      },
      "max_misses": 4,
      "scenes": {
        "base": {
          "eligible_count": 0,
          "cheapest_at_98": null,
          "premium_minus_simple": {
            "n": 150,
            "mean_k": 562.58666667,
            "sd_k": 1122.55668867,
            "ci95_k": [
              381.47247208,
              743.70086125
            ],
            "positive": 105,
            "zero": 0,
            "negative": 45
          },
          "impossible": {
            "min_lost_free": 0,
            "min_lost_fixed4": 39,
            "locked4_lost": 36
          },
          "methods": {
            "periodic": {
              "operating_k": 54646.46666667,
              "full_k": 56237.26666667,
              "mean_fill": 0.92222213,
              "met": 0,
              "eligible": false,
              "through": "5825/6623",
              "any_below90": 150,
              "any_short3": 150
            },
            "baseline": {
              "operating_k": 49732.72,
              "full_k": 52634.48,
              "mean_fill": 0.89727881,
              "met": 0,
              "eligible": false,
              "through": "11237/13246",
              "any_below90": 150,
              "any_short3": 150
            },
            "reference": {
              "operating_k": 48023.24666667,
              "full_k": 49476.12666667,
              "mean_fill": 0.93639162,
              "met": 0,
              "eligible": false,
              "through": "11989/13381",
              "any_below90": 150,
              "any_short3": 150
            },
            "simple": {
              "operating_k": 46133.23333333,
              "full_k": 48347.39333333,
              "mean_fill": 0.93073172,
              "met": 0,
              "eligible": false,
              "through": "11194/12375",
              "any_below90": 150,
              "any_short3": 150
            },
            "candidate": {
              "operating_k": 46021.67333333,
              "full_k": 47375.83333333,
              "mean_fill": 0.94595735,
              "met": 0,
              "eligible": false,
              "through": "11646/12617",
              "any_below90": 150,
              "any_short3": 150
            },
            "state": {
              "operating_k": 45630.78666667,
              "full_k": 46979.02666667,
              "mean_fill": 0.94859593,
              "met": 1,
              "eligible": false,
              "through": "2557/2787",
              "any_below90": 150,
              "any_short3": 150
            },
            "premium": {
              "operating_k": 46695.82,
              "full_k": 48186.06,
              "mean_fill": 0.96261434,
              "met": 3,
              "eligible": false,
              "through": "13106/13935",
              "any_below90": 150,
              "any_short3": 150
            },
            "shield": {
              "operating_k": 48018.54,
              "full_k": 49698.7,
              "mean_fill": 0.96886588,
              "met": 18,
              "eligible": false,
              "through": "13123/13924",
              "any_below90": 149,
              "any_short3": 149
            },
            "reserve": {
              "operating_k": 46696.20666667,
              "full_k": 48186.44666667,
              "mean_fill": 0.96261551,
              "met": 3,
              "eligible": false,
              "through": "13106/13935",
              "any_below90": 150,
              "any_short3": 150
            }
          },
          "posthoc_frontier": [
            {
              "method": "state",
              "through": "2557/2787"
            },
            {
              "method": "candidate",
              "through": "11646/12617"
            },
            {
              "method": "premium",
              "through": "13106/13935"
            },
            {
              "method": "shield",
              "through": "13123/13924"
            }
          ]
        },
        "shift": {
          "eligible_count": 7,
          "cheapest_at_98": "premium",
          "premium_minus_simple": {
            "n": 150,
            "mean_k": 1320.67333333,
            "sd_k": 336.07151078,
            "ci95_k": [
              1266.45128681,
              1374.89537986
            ],
            "positive": 150,
            "zero": 0,
            "negative": 0
          },
          "impossible": {
            "min_lost_free": 0,
            "min_lost_fixed4": 0,
            "locked4_lost": 0
          },
          "methods": {
            "periodic": {
              "operating_k": 62284.52666667,
              "full_k": 62292.20666667,
              "mean_fill": 0.99832777,
              "met": 150,
              "eligible": true,
              "through": "4552/4571",
              "any_below90": 110,
              "any_short3": 27
            },
            "baseline": {
              "operating_k": 50586.46666667,
              "full_k": 50603.82666667,
              "mean_fill": 0.99919504,
              "met": 150,
              "eligible": true,
              "through": "4805/4817",
              "any_below90": 34,
              "any_short3": 1
            },
            "reference": {
              "operating_k": 54953.94666667,
              "full_k": 54955.94666667,
              "mean_fill": 0.9995691,
              "met": 150,
              "eligible": true,
              "through": "5129/5138",
              "any_below90": 22,
              "any_short3": 0
            },
            "simple": {
              "operating_k": 37812.34,
              "full_k": 38290.74,
              "mean_fill": 0.98292665,
              "met": 111,
              "eligible": false,
              "through": "4849/4989",
              "any_below90": 148,
              "any_short3": 66
            },
            "candidate": {
              "operating_k": 38133.55333333,
              "full_k": 38495.31333333,
              "mean_fill": 0.98650318,
              "met": 140,
              "eligible": false,
              "through": "1217/1244",
              "any_below90": 148,
              "any_short3": 53
            },
            "state": {
              "operating_k": 47119.12666667,
              "full_k": 47121.76666667,
              "mean_fill": 0.99936151,
              "met": 150,
              "eligible": true,
              "through": "5129/5138",
              "any_below90": 28,
              "any_short3": 0
            },
            "premium": {
              "operating_k": 39133.01333333,
              "full_k": 39461.65333333,
              "mean_fill": 0.99486904,
              "met": 150,
              "eligible": true,
              "through": "1765/1782",
              "any_below90": 100,
              "any_short3": 15
            },
            "shield": {
              "operating_k": 40314.41333333,
              "full_k": 40596.49333333,
              "mean_fill": 0.99759531,
              "met": 150,
              "eligible": true,
              "through": "583/586",
              "any_below90": 62,
              "any_short3": 4
            },
            "reserve": {
              "operating_k": 44803.16,
              "full_k": 44822.44,
              "mean_fill": 0.99923113,
              "met": 150,
              "eligible": true,
              "through": "2615/2621",
              "any_below90": 30,
              "any_short3": 0
            }
          },
          "posthoc_frontier": [
            {
              "method": "simple",
              "through": "4849/4989"
            },
            {
              "method": "candidate",
              "through": "1217/1244"
            },
            {
              "method": "premium",
              "through": "1765/1782"
            },
            {
              "method": "shield",
              "through": "583/586"
            },
            {
              "method": "reserve",
              "through": "2615/2621"
            },
            {
              "method": "state",
              "through": "5129/5138"
            }
          ]
        },
        "reversal": {
          "eligible_count": 0,
          "cheapest_at_98": null,
          "premium_minus_simple": {
            "n": 150,
            "mean_k": -8960.70666667,
            "sd_k": 4085.17308834,
            "ci95_k": [
              -9619.81176228,
              -8301.60157105
            ],
            "positive": 0,
            "zero": 0,
            "negative": 150
          },
          "impossible": {
            "min_lost_free": 0,
            "min_lost_fixed4": 10,
            "locked4_lost": 0
          },
          "methods": {
            "periodic": {
              "operating_k": 70650.41333333,
              "full_k": 75713.13333333,
              "mean_fill": 0.84272917,
              "met": 0,
              "eligible": false,
              "through": "10070/13121",
              "any_below90": 150,
              "any_short3": 150
            },
            "baseline": {
              "operating_k": 70032.28666667,
              "full_k": 78141.80666667,
              "mean_fill": 0.78505686,
              "met": 0,
              "eligible": false,
              "through": "9459/13442",
              "any_below90": 150,
              "any_short3": 150
            },
            "reference": {
              "operating_k": 65500.86666667,
              "full_k": 72020.38666667,
              "mean_fill": 0.84198858,
              "met": 0,
              "eligible": false,
              "through": "5102/6721",
              "any_below90": 150,
              "any_short3": 150
            },
            "simple": {
              "operating_k": 68807.26,
              "full_k": 75700.86,
              "mean_fill": 0.76405375,
              "met": 0,
              "eligible": false,
              "through": "4605/6721",
              "any_below90": 150,
              "any_short3": 150
            },
            "candidate": {
              "operating_k": 61892.69333333,
              "full_k": 63939.65333333,
              "mean_fill": 0.84518239,
              "met": 0,
              "eligible": false,
              "through": "11445/14227",
              "any_below90": 150,
              "any_short3": 150
            },
            "state": {
              "operating_k": 60591.37333333,
              "full_k": 65825.93333333,
              "mean_fill": 0.85238398,
              "met": 0,
              "eligible": false,
              "through": "10711/13952",
              "any_below90": 150,
              "any_short3": 150
            },
            "premium": {
              "operating_k": 59846.55333333,
              "full_k": 61600.95333333,
              "mean_fill": 0.8733249,
              "met": 0,
              "eligible": false,
              "through": "2543/3064",
              "any_below90": 150,
              "any_short3": 150
            },
            "shield": {
              "operating_k": 58793.72,
              "full_k": 60556.76,
              "mean_fill": 0.89066767,
              "met": 0,
              "eligible": false,
              "through": "2577/3064",
              "any_below90": 150,
              "any_short3": 150
            },
            "reserve": {
              "operating_k": 56995.62,
              "full_k": 59365.7,
              "mean_fill": 0.90589222,
              "met": 0,
              "eligible": false,
              "through": "5760/6721",
              "any_below90": 150,
              "any_short3": 150
            }
          },
          "posthoc_frontier": [
            {
              "method": "reserve",
              "through": "5760/6721"
            }
          ]
        }
      },
      "worst_shift_premium": {
        "seed": 2758185422088,
        "scene": "shift",
        "method": "premium",
        "met": true,
        "fill_rate": 0.9882227,
        "trips": 311,
        "transport_k": 7775,
        "holding_k": 30307,
        "shortage_cost_k": 660,
        "idle_bundle_days": 30307,
        "revision_k": 300,
        "operating_k": 39042,
        "full_k": 39942,
        "terminal_cost_k": 900,
        "terminal_shortfall_bundles": 75,
        "demand_bundles": 4670,
        "served_bundles": 4615,
        "shortage_bundles": 55,
        "machines_short3": 0,
        "machine_days_short": 27,
        "below90": 5,
        "empty_trips": 1
      },
      "mean_lost_days_7_to_9_reversal_premium": 1301.68666667,
      "stop": "Nếu không có lịch đủ chứng cứ ở 98% thì không chọn. Kiểm cả từng máy."
    }
  }
};
