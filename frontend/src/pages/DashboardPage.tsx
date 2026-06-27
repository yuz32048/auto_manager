import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getHealth, listFiles, listNotes, recentActivities, type Activity } from "../api/client";
import { PageHeader } from "../components/PageHeader";

type DashboardStats = {
  notes: number;
  favorites: number;
  files: number;
};

const actionLabels: Record<string, string> = {
  create: "创建笔记",
  update: "编辑笔记",
  view: "浏览笔记",
  favorite: "收藏笔记",
  unfavorite: "取消收藏"
};

export function DashboardPage() {
  const [apiStatus, setApiStatus] = useState("检查中");
  const [stats, setStats] = useState<DashboardStats>({ notes: 0, favorites: 0, files: 0 });
  const [activities, setActivities] = useState<Activity[]>([]);

  useEffect(() => {
    getHealth()
      .then((res) => setApiStatus(res.status === "ok" ? "正常" : res.status))
      .catch(() => setApiStatus("不可用"));

    Promise.all([listNotes(), listFiles(), recentActivities()])
      .then(([notes, files, activityData]) => {
        setStats({
          notes: notes.length,
          favorites: notes.filter((note) => note.is_favorite).length + files.filter((file) => file.is_favorite).length,
          files: files.length
        });
        setActivities(activityData.slice(0, 6));
      })
      .catch(() => setActivities([]));
  }, []);

  const metricItems = [
    { label: "笔记", value: stats.notes, icon: "N", to: "/notes" },
    { label: "收藏", value: stats.favorites, icon: "*", to: "/favorites" },
    { label: "文件", value: stats.files, icon: "F", to: "/files" }
  ];

  return (
    <div className="page-stack">
      <PageHeader
        title="个人知识管理平台"
        description="用于管理笔记、收藏内容、上传文件、内容总结和资料导出的课程项目。"
        actions={<Link className="primary-button" to="/notes/new">新建笔记</Link>}
      />

      <section className="status-strip">
        <span>后端状态</span>
        <strong className={apiStatus === "正常" ? "success-text" : ""}>{apiStatus}</strong>
      </section>

      <section className="metric-grid dashboard-three">
        {metricItems.map((item) => (
          <Link className="metric-card metric-link" to={item.to} key={item.label}>
            <span className="metric-icon" aria-hidden="true">{item.icon}</span>
            <span>{item.label}</span>
            <strong>{item.value}</strong>
          </Link>
        ))}
      </section>

      <section className="dashboard-grid">
        <article className="panel">
          <h2>最近活动</h2>
          {activities.length === 0 ? (
            <p className="placeholder-line">暂无最近活动。</p>
          ) : (
            <div className="timeline">
              {activities.map((activity) => (
                <div className="timeline-item done" key={activity.id}>
                  {actionLabels[activity.action] ?? activity.action}
                  {activity.note_id ? ` #${activity.note_id}` : ""}
                </div>
              ))}
            </div>
          )}
        </article>
      </section>
    </div>
  );
}
