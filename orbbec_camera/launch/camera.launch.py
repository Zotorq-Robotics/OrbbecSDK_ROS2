# camera 的独立启动文件：以 orbbec_camera_node 启动前后两台 Gemini 335Le，不依赖 zotorq_bringup，
# 单独编译本包即可测试。两个节点分别以命名空间 front_camera、rear_camera 与节点名 front_camera_driver、
# rear_camera_driver 运行，话题为 /front_camera/...、/rear_camera/...；点云由 depth/points 重映射为 points，
# 即 /front_camera/points、/rear_camera/points。网络地址等参数见 config/<节点名>/<节点名>.yaml。
# 机型配置取 config/<节点名>/<节点名>_<机型>.yaml：文件名最后一个下划线与 .yaml 之间为机型名，主机名以机型名
# 开头即匹配（不区分大小写），多个文件匹配时取机型名最长者，没有匹配时用 <节点名>.yaml。
# TF 由整机 URDF 发布（参数文件中的 publish_tf 为 false），本文件不启动 robot_state_publisher。
import glob
import os
import socket

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _config(*parts):
    return os.path.join(get_package_share_directory('orbbec_camera'), 'config', *parts)


def _model_params(module, hostname):
    """按主机名选出机型参数文件：文件名最后一个下划线与 .yaml 之间为机型名，主机名以机型名开头即匹配
    （不区分大小写），多个文件匹配时取机型名最长者；没有匹配时返回 None。"""
    best = None
    for path in glob.glob(_config(module, f'{module}_*.yaml')):
        model = os.path.splitext(os.path.basename(path))[0].rsplit('_', 1)[-1]
        if model and hostname.upper().startswith(model.upper()):
            if best is None or len(model) > len(best[0]):
                best = (model, path)
    return None if best is None else best[1]


def _node(module, node_name, namespace, hostname, extra_params_file):
    params_file = _model_params(module, hostname) or _config(module, f'{module}.yaml')
    params = [params_file]
    if extra_params_file:
        params.append(extra_params_file)
    return [LogInfo(msg=f'{node_name} 机型参数（hostname={hostname}）：{params_file}'),
            Node(package='orbbec_camera',
                 executable='orbbec_camera_node',
                 name=node_name,
                 namespace=namespace,
                 parameters=params,
                 remappings=[('depth/points', 'points')],
                 output='screen')]


def _actions(context):
    hostname = LaunchConfiguration('hostname').perform(context)
    extra = LaunchConfiguration('extra_params_file').perform(context)
    return (_node('front_camera_driver', 'front_camera_driver', 'front_camera', hostname, extra) +
            _node('rear_camera_driver', 'rear_camera_driver', 'rear_camera', hostname, extra))


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('hostname', default_value=socket.gethostname(),
                              description='用于选择机型参数的主机名，缺省取本机 hostname'),
        DeclareLaunchArgument('extra_params_file', default_value='',
                              description='最后加载、覆盖产品取值的参数文件（YAML）；空串表示不加载'),
        OpaqueFunction(function=_actions),
    ])
