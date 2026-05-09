import time

from utils.lcvf.subalgorithm1 import subalgorithm1


def subalgorithm2(df_en, df_ev, Upper_Pc, Lower_Pc, qtd_while, tabela_resultados, results_dir):
    """
    Binary-search loop to find the valley-filling ceiling Pc.

    Returns:
        Flag, df_en, df_ev, tabela_resultados
    """
    Pc_counter = 1

    for j in range(qtd_while):
        Pc = (Upper_Pc + Lower_Pc) / 2

        Flag, df_en, df_ev, tabela_resultados = subalgorithm1(
            df_en, df_ev, Pc, Pc_counter, tabela_resultados, results_dir,
        )

        pc_val    = tabela_resultados.at[Pc_counter - 1, 'Pc']
        unalloc   = tabela_resultados.at[Pc_counter - 1, 'UnallocatedLoad']
        exec_time = tabela_resultados.at[Pc_counter - 1, 'ExecTime']
        flag_str  = 'OK ' if Flag == 1 else 'low'
        print(f'  k={Pc_counter:2d}  Pc={pc_val:>12,.2f}  unalloc={unalloc:>10,.2f}  [{flag_str}]  ({exec_time:.1f}s)')

        if Flag == 1:
            Upper_Pc = Pc
        else:
            Lower_Pc = Pc

        Pc_counter += 1

    return Flag, df_en, df_ev, tabela_resultados